import json
import random
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, update
from sqlmodel import Session, select

from app.db.database import get_session
from app.db.models import (
    Attempt,
    Learner,
    PendingQuestion,
    PracticeSession,
    Skill,
    SkillMastery,
    utc_now,
)
from app.deps import AuthContext, get_owned_session_or_404, require_auth_context
from app.generators import get_distractor_label, get_generator
from app.generators.base import question_fingerprint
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
from app.services.reveal import MAX_LEARN_ATTEMPTS, answer_revealed
from app.services.selector import select_next_skill

router = APIRouter(prefix="/api/sessions", tags=["sessions"])

TIMER_GRACE_SECONDS = 5
# Statutory MTC pacing: 25 items, 6 seconds to answer each, a 3 second pause between items.
MTC_ITEM_COUNT = 25
MTC_ITEM_SECONDS = 6
MTC_PAUSE_SECONDS = 3
# Allows for network and render latency so a learner answering at 5.9s is not marked late.
MTC_GRACE_SECONDS = 2
# How many fresh seeds to try before accepting a question already seen in the session.
REPEAT_RETRY_LIMIT = 25


def _default_timer_seconds(mode: str, year_band: str, target_count: int) -> int | None:
    if mode == "sprint":
        return 300 if year_band == "Y4" else 600
    if mode == "mock":
        return max(300, target_count * 60)
    return None


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def expire_if_timed_out(db: Session, ps: PracticeSession) -> bool:
    """End a timed session whose clock has run out. Returns True if the session is now over."""
    if ps.ended_at is not None:
        return True
    if ps.timer_seconds is None:
        return False
    started = _ensure_utc(ps.started_at)
    if (utc_now() - started).total_seconds() <= ps.timer_seconds + TIMER_GRACE_SECONDS:
        return False
    ps.ended_at = started + timedelta(seconds=ps.timer_seconds)
    db.commit()
    db.refresh(ps)
    return True


def primary_attempt_count(db: Session, session_id: str) -> int:
    return db.exec(
        select(func.count())
        .select_from(Attempt)
        .where(Attempt.session_id == session_id, Attempt.is_retry == False)
    ).one()


def question_attempts(db: Session, session_id: str, question_id: str) -> list[Attempt]:
    return list(
        db.exec(
            select(Attempt)
            .where(Attempt.session_id == session_id, Attempt.question_id == question_id)
            .order_by(Attempt.created_at.asc())
        ).all()
    )


def claim_first_grade(db: Session, question_id: str, now: datetime) -> bool:
    """Atomically mark a question graded. True only for the first caller."""
    result = db.execute(
        update(PendingQuestion)
        .where(PendingQuestion.question_id == question_id, PendingQuestion.graded_at.is_(None))
        .values(graded_at=now)
    )
    return result.rowcount == 1


def client_question(
    q: Question,
    skill_title: str | None,
    hints_given: int,
    elapsed_ms: int = 0,
) -> dict:
    data = q.sanitize_for_client()
    if skill_title:
        data["skill_title"] = skill_title
    data["hints_given"] = hints_given
    data["elapsed_ms"] = max(0, elapsed_ms)
    return data


def build_session_response(
    db: Session,
    ps: PracticeSession,
    include_snapshots: bool = False,
    skill_map: dict[str, Skill] | None = None,
) -> SessionResponse:
    attempts_rows = list(
        db.exec(
            select(Attempt)
            .where(Attempt.session_id == ps.id)
            .order_by(Attempt.created_at.asc())
        ).all()
    )
    if skill_map is None:
        skill_map = {s.id: s for s in db.exec(select(Skill)).all()}
    by_question: dict[str, list[Attempt]] = {}
    for a in attempts_rows:
        by_question.setdefault(a.question_id, []).append(a)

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
        snap = json.loads(a.question_snapshot_json)
        revealed = answer_revealed(ps, by_question.get(a.question_id, [a]))
        summaries.append(
            AttemptSummary(
                id=a.id,
                question_id=a.question_id,
                skill_id=a.skill_id,
                skill_title=sk.title if sk else a.skill_id,
                subject=sk.subject if sk else "maths",
                difficulty=a.difficulty,
                learner_response=a.learner_response,
                correct_answer=snap.get("answer") if revealed else None,
                is_correct=a.is_correct,
                is_retry=a.is_retry,
                distractor_tag=a.distractor_tag,
                distractor_label=get_distractor_label(a.distractor_tag),
                hints_used=a.hints_used,
                time_ms=a.time_ms,
                created_at=a.created_at,
                question_snapshot=snap if include_snapshots else None,
            )
        )

    return SessionResponse(
        id=ps.id,
        mode=ps.mode,
        year_band=ps.year_band,
        exam_board=ps.exam_board,
        subject_filter=ps.subject_filter,
        skill_filter=ps.skill_filter,
        preset=ps.preset,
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
    req: CreateSessionRequest,
    ctx: AuthContext = Depends(require_auth_context),
    db: Session = Depends(get_session),
) -> SessionResponse:
    if req.mode == "mock":
        raise HTTPException(
            status_code=400,
            detail="Mock exam mode unlocks in Phase 2 (Year 5/6). Choose Learn, Practice, or Sprint.",
        )

    mode = req.mode
    subject_filter = req.subject_filter
    skill_filter = req.skill_filter
    target_count = req.target_count
    timer_seconds = _default_timer_seconds(mode, req.year_band, target_count)

    if req.preset == "mtc":
        mode = "sprint"
        subject_filter = "maths"
        skill_filter = "maths.times_tables_inverse"
        target_count = MTC_ITEM_COUNT
        # Each item is timed on its own; the session clock only stops an abandoned check.
        timer_seconds = MTC_ITEM_COUNT * (MTC_ITEM_SECONDS + MTC_PAUSE_SECONDS) + 30

    # Verify at least one skill exists for requested band/subject/skill
    try:
        select_next_skill(
            db,
            learner_id=ctx.learner.id,
            year_band=req.year_band,
            subject_filter=subject_filter,
            skill_filter=skill_filter,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    ps = PracticeSession(
        id=str(uuid.uuid4()),
        learner_id=ctx.learner.id,
        mode=mode,
        year_band=req.year_band,
        exam_board=req.exam_board,
        subject_filter=subject_filter,
        skill_filter=skill_filter,
        preset=req.preset,
        target_count=target_count,
        timer_seconds=timer_seconds,
        started_at=utc_now(),
    )
    db.add(ps)
    db.commit()
    db.refresh(ps)
    return build_session_response(db, ps)


@router.get("/{session_id}", response_model=SessionResponse)
def get_session_state(
    session_id: str,
    ctx: AuthContext = Depends(require_auth_context),
    db: Session = Depends(get_session),
) -> SessionResponse:
    ps = get_owned_session_or_404(db, session_id, ctx.account.id)
    expire_if_timed_out(db, ps)
    return build_session_response(db, ps, include_snapshots=ps.ended_at is not None)


@router.get("/{session_id}/next")
def next_question(
    session_id: str,
    ctx: AuthContext = Depends(require_auth_context),
    db: Session = Depends(get_session),
) -> dict:
    ps = get_owned_session_or_404(db, session_id, ctx.account.id)
    if ps.ended_at is not None:
        raise HTTPException(status_code=400, detail="Session has already ended")
    if expire_if_timed_out(db, ps):
        raise HTTPException(status_code=409, detail="Time is up for this session.")
    if primary_attempt_count(db, session_id) >= ps.target_count:
        raise HTTPException(status_code=409, detail="Session target reached. Finish to see your summary.")

    latest = db.exec(
        select(PendingQuestion)
        .where(PendingQuestion.session_id == session_id)
        .order_by(PendingQuestion.created_at.desc())
        .limit(1)
    ).first()

    # Re-serve an unanswered question so reloading the page cannot skip it.
    if latest is not None and latest.graded_at is None:
        q = Question.model_validate_json(latest.question_json)
        skill = db.get(Skill, latest.skill_id)
        elapsed_ms = max(0, int((utc_now() - _ensure_utc(latest.created_at)).total_seconds() * 1000))
        return client_question(q, skill.title if skill else None, latest.hints_given, elapsed_ms)

    learner_row = db.get(Learner, ps.learner_id)
    difficulty_cap = learner_row.difficulty_cap if learner_row else 3

    skill, difficulty = select_next_skill(
        db,
        learner_id=ps.learner_id,
        year_band=ps.year_band,
        subject_filter=ps.subject_filter,
        difficulty_cap=difficulty_cap,
        exclude_skill_id=latest.skill_id if latest else None,
        skill_filter=ps.skill_filter,
    )

    gen_params = json.loads(skill.generator_params_json or "{}")
    if skill.id.startswith("english.comprehension"):
        used_passage_q_ids: list[str] = []
        last_passage_id: str | None = None
        prior_json = db.exec(
            select(PendingQuestion.question_json)
            .where(
                PendingQuestion.session_id == session_id,
                PendingQuestion.skill_id.startswith("english.comprehension"),
            )
            .order_by(PendingQuestion.created_at.desc())
        ).all()
        for raw in prior_json:
            try:
                meta = json.loads(raw).get("metadata") or {}
            except json.JSONDecodeError:
                continue
            if "passage_question_id" in meta:
                used_passage_q_ids.append(meta["passage_question_id"])
            if last_passage_id is None and "passage_id" in meta:
                last_passage_id = meta["passage_id"]
        gen_params["exclude_question_ids"] = used_passage_q_ids
        if ps.subject_filter == "english" and last_passage_id:
            gen_params["passage_id"] = last_passage_id
    elif skill.subject == "english":
        used_item_keys: list[str] = []
        prior_json = db.exec(
            select(PendingQuestion.question_json)
            .where(
                PendingQuestion.session_id == session_id,
                PendingQuestion.skill_id == skill.id,
            )
            .order_by(PendingQuestion.created_at.desc())
        ).all()
        for raw in prior_json:
            try:
                meta = json.loads(raw).get("metadata") or {}
            except json.JSONDecodeError:
                continue
            if "item_key" in meta:
                used_item_keys.append(meta["item_key"])
        if used_item_keys:
            gen_params["exclude_item_keys"] = used_item_keys

    if ps.preset == "mtc":
        gen_params["mtc"] = True

    prior_skill_json = db.exec(
        select(PendingQuestion.question_json).where(
            PendingQuestion.session_id == session_id,
            PendingQuestion.skill_id == skill.id,
        )
    ).all()
    seen_fingerprints: set[str] = set()
    for raw in prior_skill_json:
        try:
            seen_fingerprints.add(question_fingerprint(Question.model_validate_json(raw)))
        except ValueError:
            continue

    gen_fn = get_generator(skill.generator_key)
    q: Question = gen_fn(difficulty, random.randint(1, 10_000_000), gen_params or None)
    for _ in range(REPEAT_RETRY_LIMIT - 1):
        if question_fingerprint(q) not in seen_fingerprints:
            break
        q = gen_fn(difficulty, random.randint(1, 10_000_000), gen_params or None)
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
    return client_question(q, skill.title, 0)


@router.post("/{session_id}/grade", response_model=GradeResponse)
def grade_attempt(
    session_id: str,
    req: GradeRequest,
    ctx: AuthContext = Depends(require_auth_context),
    db: Session = Depends(get_session),
) -> GradeResponse:
    ps = get_owned_session_or_404(db, session_id, ctx.account.id)
    if ps.ended_at is not None:
        raise HTTPException(status_code=409, detail="Session has already ended.")
    if expire_if_timed_out(db, ps):
        raise HTTPException(status_code=409, detail="Time is up for this session.")

    pending = db.get(PendingQuestion, req.question_id)
    if pending is None or pending.session_id != session_id:
        raise HTTPException(status_code=404, detail="Question not found for this session")

    question = Question.model_validate_json(pending.question_json)
    now = utc_now()
    is_retry = not claim_first_grade(db, req.question_id, now)
    prior = question_attempts(db, session_id, req.question_id)

    if is_retry and ps.mode != "learn":
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Question already graded in this mode; retries are only allowed in Learn mode.",
        )
    if is_retry and answer_revealed(ps, prior):
        db.rollback()
        raise HTTPException(status_code=409, detail="No more tries left on this question.")

    is_correct, distractor_tag = grade_response(question, req.response)
    if ps.preset == "mtc":
        answered_after = (now - _ensure_utc(pending.created_at)).total_seconds()
        if answered_after > MTC_ITEM_SECONDS + MTC_GRACE_SECONDS or not req.response.strip():
            is_correct, distractor_tag = False, "mtc_time_out"
    # The client's count can only raise the figure; the server's count of hints served is the floor.
    hints_used = max(req.hints_used, pending.hints_given)

    attempt = Attempt(
        id=str(uuid.uuid4()),
        learner_id=ps.learner_id,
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
        hints_used=hints_used,
        time_ms=req.time_ms,
        created_at=now,
    )
    db.add(attempt)

    mastery = db.get(SkillMastery, (ps.learner_id, question.skill_id))
    if mastery is None:
        mastery = SkillMastery(
            learner_id=ps.learner_id,
            skill_id=question.skill_id,
            mastery_score=0.30,
            streak=0,
            attempts_count=0,
            next_review_at=now,
            updated_at=now,
        )
        db.add(mastery)

    if not is_retry:
        update_skill_mastery(mastery, is_correct=is_correct, hints_used=hints_used, now=now)

    db.commit()
    db.refresh(mastery)

    all_attempts = [*prior, attempt]
    revealed = answer_revealed(ps, all_attempts)
    eliminated_options: list[str] = []
    for a in all_attempts:
        if not a.is_correct:
            val = a.learner_response.strip().upper() if question.interaction == "mcq" else a.learner_response.strip()
            if val and val not in eliminated_options:
                eliminated_options.append(val)

    return GradeResponse(
        attempt_id=attempt.id,
        is_correct=is_correct,
        is_retry=is_retry,
        attempt_number=len(all_attempts),
        max_attempts=MAX_LEARN_ATTEMPTS if ps.mode == "learn" else 1,
        eliminated_options=eliminated_options,
        correct_answer=question.answer if revealed else None,
        explanation=question.explanation if revealed else None,
        distractor_tag=distractor_tag,
        distractor_label=get_distractor_label(distractor_tag),
        can_retry=ps.mode == "learn" and not revealed,
        updated_mastery=UpdatedMasteryDTO(
            skill_id=mastery.skill_id,
            mastery_score=mastery.mastery_score,
            streak=mastery.streak,
            attempts_count=mastery.attempts_count,
            next_review_at=mastery.next_review_at,
        ),
    )


@router.post("/{session_id}/end", response_model=SessionResponse)
def end_session(
    session_id: str,
    ctx: AuthContext = Depends(require_auth_context),
    db: Session = Depends(get_session),
) -> SessionResponse:
    ps = get_owned_session_or_404(db, session_id, ctx.account.id)
    if not expire_if_timed_out(db, ps):
        ps.ended_at = utc_now()
        db.commit()
        db.refresh(ps)
    return build_session_response(db, ps, include_snapshots=True)
