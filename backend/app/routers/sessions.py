import json
import random
import uuid
from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.db.database import get_session
from app.db.models import (
    Attempt,
    LearnerSettings,
    PendingQuestion,
    PracticeSession,
    Skill,
    SkillMastery,
    utc_now,
)
from app.generators import get_distractor_label, get_generator
from app.schemas.api import (
    AttemptSummary,
    CreateSessionRequest,
    GradeRequest,
    GradeResponse,
    SessionResponse,
    UpdatedMasteryDTO,
)
from app.schemas.question import Question
from app.services.grading import grade_response
from app.services.mastery import update_skill_mastery
from app.services.selector import select_next_skill

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


def _default_timer_seconds(mode: str, year_band: str, target_count: int) -> int | None:
    if mode == "sprint":
        return 300 if year_band == "Y4" else 600
    if mode == "mock":
        return max(300, target_count * 60)
    return None


def _ensure_utc(dt):
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def build_session_response(
    db: Session, ps: PracticeSession, include_snapshots: bool = False
) -> SessionResponse:
    attempts_rows = list(
        db.exec(
            select(Attempt)
            .where(Attempt.session_id == ps.id)
            .order_by(Attempt.created_at.asc())
        ).all()
    )
    skill_map = {s.id: s for s in db.exec(select(Skill)).all()}
    primary_attempts = [a for a in attempts_rows if not a.is_retry]
    correct_count = sum(1 for a in primary_attempts if a.is_correct)
    avg_time = (
        int(sum(a.time_ms for a in primary_attempts) / len(primary_attempts))
        if primary_attempts
        else 0
    )

    remaining: int | None = None
    if ps.timer_seconds is not None:
        if ps.ended_at is not None:
            remaining = 0
        else:
            elapsed = int((utc_now() - _ensure_utc(ps.started_at)).total_seconds())
            remaining = max(0, ps.timer_seconds - elapsed)

    summaries: list[AttemptSummary] = []
    for a in primary_attempts:
        sk = skill_map.get(a.skill_id)
        snap_dict = json.loads(a.question_snapshot_json) if include_snapshots else None
        correct_ans = (
            json.loads(a.question_snapshot_json).get("answer")
            if (ps.mode != "mock" or ps.ended_at is not None)
            else None
        )
        summaries.append(
            AttemptSummary(
                id=a.id,
                question_id=a.question_id,
                skill_id=a.skill_id,
                skill_title=sk.title if sk else a.skill_id,
                subject=sk.subject if sk else "maths",
                difficulty=a.difficulty,
                learner_response=a.learner_response,
                correct_answer=correct_ans,
                is_correct=a.is_correct,
                is_retry=a.is_retry,
                distractor_tag=a.distractor_tag,
                distractor_label=get_distractor_label(a.distractor_tag),
                hints_used=a.hints_used,
                time_ms=a.time_ms,
                created_at=a.created_at,
                question_snapshot=snap_dict,
            )
        )

    return SessionResponse(
        id=ps.id,
        mode=ps.mode,
        year_band=ps.year_band,
        exam_board=ps.exam_board,
        subject_filter=ps.subject_filter,
        target_count=ps.target_count,
        timer_seconds=ps.timer_seconds,
        started_at=ps.started_at,
        ended_at=ps.ended_at,
        completed_count=len(primary_attempts),
        correct_count=correct_count,
        avg_time_ms=avg_time,
        remaining_seconds=remaining,
        attempts=summaries,
    )


@router.post("", response_model=SessionResponse)
def create_session(
    req: CreateSessionRequest, db: Session = Depends(get_session)
) -> SessionResponse:
    if req.mode == "mock":
        raise HTTPException(
            status_code=400,
            detail="Mock exam mode unlocks in Phase 2 (Year 5/6). Choose Learn, Practice, or Sprint.",
        )

    # Verify at least one skill exists for requested band/subject
    try:
        select_next_skill(db, year_band=req.year_band, subject_filter=req.subject_filter)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    ps = PracticeSession(
        id=str(uuid.uuid4()),
        mode=req.mode,
        year_band=req.year_band,
        exam_board=req.exam_board,
        subject_filter=req.subject_filter,
        target_count=req.target_count,
        timer_seconds=_default_timer_seconds(req.mode, req.year_band, req.target_count),
        started_at=utc_now(),
    )
    db.add(ps)
    db.commit()
    db.refresh(ps)
    return build_session_response(db, ps)


@router.get("/{session_id}", response_model=SessionResponse)
def get_session_state(session_id: str, db: Session = Depends(get_session)) -> SessionResponse:
    ps = db.get(PracticeSession, session_id)
    if ps is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return build_session_response(db, ps, include_snapshots=ps.ended_at is not None)


@router.get("/{session_id}/next")
def next_question(session_id: str, db: Session = Depends(get_session)) -> dict:
    ps = db.get(PracticeSession, session_id)
    if ps is None:
        raise HTTPException(status_code=404, detail="Session not found")
    if ps.ended_at is not None:
        raise HTTPException(status_code=400, detail="Session has already ended")

    settings_row = db.get(LearnerSettings, 1)
    difficulty_cap = settings_row.difficulty_cap if settings_row else 3

    # Inspect prior pending questions in this session to avoid immediate skill repeats & comprehension dupes
    prior_pending = list(
        db.exec(
            select(PendingQuestion)
            .where(PendingQuestion.session_id == session_id)
            .order_by(PendingQuestion.created_at.desc())
        ).all()
    )
    last_skill_id = prior_pending[0].skill_id if prior_pending else None

    used_passage_q_ids: list[str] = []
    last_passage_id: str | None = None
    for pq in prior_pending:
        try:
            q_data = json.loads(pq.question_json)
            meta = q_data.get("metadata") or {}
            if "passage_question_id" in meta:
                used_passage_q_ids.append(meta["passage_question_id"])
            if last_passage_id is None and "passage_id" in meta:
                last_passage_id = meta["passage_id"]
        except json.JSONDecodeError:
            continue

    skill, difficulty = select_next_skill(
        db,
        year_band=ps.year_band,
        subject_filter=ps.subject_filter,
        difficulty_cap=difficulty_cap,
        exclude_skill_id=last_skill_id,
    )

    gen_params = json.loads(skill.generator_params_json or "{}")
    if skill.id.startswith("english.comprehension"):
        gen_params["exclude_question_ids"] = used_passage_q_ids
        if ps.subject_filter == "english" and last_passage_id:
            gen_params["passage_id"] = last_passage_id

    seed = random.randint(1, 10_000_000)
    gen_fn = get_generator(skill.generator_key)
    q: Question = gen_fn(difficulty, seed, gen_params or None)
    # Assign unique runtime UUID for pending_questions storage while keeping seed reproducible
    q = q.model_copy(update={"id": str(uuid.uuid4())})

    db.add(
        PendingQuestion(
            question_id=q.id,
            session_id=session_id,
            skill_id=skill.id,
            question_json=q.model_dump_json(),
            created_at=utc_now(),
        )
    )
    db.commit()

    sanitized = q.sanitize_for_client()
    sanitized["skill_title"] = skill.title
    return sanitized


@router.post("/{session_id}/grade", response_model=GradeResponse)
def grade_attempt(
    session_id: str, req: GradeRequest, db: Session = Depends(get_session)
) -> GradeResponse:
    ps = db.get(PracticeSession, session_id)
    if ps is None:
        raise HTTPException(status_code=404, detail="Session not found")

    pending = db.get(PendingQuestion, req.question_id)
    if pending is None or pending.session_id != session_id:
        raise HTTPException(status_code=404, detail="Question not found for this session")

    question = Question.model_validate_json(pending.question_json)
    is_retry = pending.graded_at is not None

    if is_retry and ps.mode != "learn":
        raise HTTPException(
            status_code=409,
            detail="Question already graded in this mode; retries are only allowed in Learn mode.",
        )

    is_correct, distractor_tag = grade_response(question, req.response)
    now = utc_now()

    attempt = Attempt(
        id=str(uuid.uuid4()),
        session_id=session_id,
        question_id=req.question_id,
        skill_id=question.skill_id,
        seed=question.seed,
        difficulty=question.difficulty,
        year_band=question.year_band,
        question_snapshot_json=pending.question_json,
        learner_response=req.response,
        is_correct=is_correct,
        is_retry=is_retry,
        distractor_tag=distractor_tag,
        hints_used=req.hints_used,
        time_ms=req.time_ms,
        created_at=now,
    )
    db.add(attempt)

    mastery = db.get(SkillMastery, question.skill_id)
    if mastery is None:
        mastery = SkillMastery(
            skill_id=question.skill_id,
            mastery_score=0.30,
            streak=0,
            attempts_count=0,
            next_review_at=now,
            updated_at=now,
        )
        db.add(mastery)

    if not is_retry:
        pending.graded_at = now
        update_skill_mastery(mastery, is_correct=is_correct, hints_used=req.hints_used, now=now)

    db.commit()
    db.refresh(mastery)

    withhold = (ps.mode == "mock" and ps.ended_at is None) or (
        ps.mode == "learn" and not is_correct
    )
    return GradeResponse(
        attempt_id=attempt.id,
        is_correct=is_correct,
        is_retry=is_retry,
        correct_answer=None if withhold else question.answer,
        explanation=None if withhold else question.explanation,
        distractor_tag=distractor_tag,
        distractor_label=get_distractor_label(distractor_tag),
        updated_mastery=UpdatedMasteryDTO(
            skill_id=mastery.skill_id,
            mastery_score=mastery.mastery_score,
            streak=mastery.streak,
            attempts_count=mastery.attempts_count,
            next_review_at=mastery.next_review_at,
        ),
    )


@router.post("/{session_id}/end", response_model=SessionResponse)
def end_session(session_id: str, db: Session = Depends(get_session)) -> SessionResponse:
    ps = db.get(PracticeSession, session_id)
    if ps is None:
        raise HTTPException(status_code=404, detail="Session not found")
    if ps.ended_at is None:
        ps.ended_at = utc_now()
        db.commit()
        db.refresh(ps)
    return build_session_response(db, ps, include_snapshots=True)

