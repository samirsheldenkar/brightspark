import json
from collections import Counter, defaultdict
from datetime import timedelta

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlmodel import Session, select

from app.config import settings
from app.db.database import get_session
from app.db.models import (
    Attempt,
    LearnerSettings,
    PracticeSession,
    Skill,
    SkillMastery,
    utc_now,
)
from app.generators import get_distractor_label
from app.routers.health import get_settings, list_skills
from app.routers.sessions import build_session_response
from app.schemas.api import (
    AttemptReplayResponse,
    AttemptSummary,
    LearnerSettingsDTO,
    ParentOverviewResponse,
    RecurringMistakeDTO,
    ResetMasteryRequest,
    SubjectPacingDTO,
    UpdateSettingsRequest,
)

router = APIRouter(prefix="/api/parent", tags=["parent"])


def require_parent_pin(x_parent_pin: str | None = Header(default=None)) -> None:
    if not x_parent_pin or x_parent_pin != settings.parent_pin:
        raise HTTPException(status_code=401, detail="Invalid or missing parent PIN")


@router.post("/verify")
def verify_pin(_: None = Depends(require_parent_pin)) -> dict:
    return {"verified": True}


@router.get("/overview", response_model=ParentOverviewResponse)
def parent_overview(
    _: None = Depends(require_parent_pin),
    db: Session = Depends(get_session),
) -> ParentOverviewResponse:
    learner_settings = get_settings(db)
    skills = list_skills(year_band=None, subject=None, db=db)
    skill_map = {s.id: s for s in skills}

    cutoff = utc_now() - timedelta(days=14)
    all_primary = list(
        db.exec(
            select(Attempt)
            .where(Attempt.is_retry == False)
            .order_by(Attempt.created_at.desc())
        ).all()
    )

    # Top 5 recurring mistakes in the last 14 days
    mistake_counts: Counter[str] = Counter()
    mistake_subject: dict[str, str] = {}
    for a in all_primary:
        created = a.created_at.replace(tzinfo=cutoff.tzinfo) if a.created_at.tzinfo is None else a.created_at
        if created >= cutoff and not a.is_correct and a.distractor_tag:
            mistake_counts[a.distractor_tag] += 1
            if a.distractor_tag not in mistake_subject and a.skill_id in skill_map:
                mistake_subject[a.distractor_tag] = skill_map[a.skill_id].subject

    top_mistakes = [
        RecurringMistakeDTO(
            distractor_tag=tag,
            label=get_distractor_label(tag) or tag,
            count=cnt,
            subject=mistake_subject.get(tag),
        )
        for tag, cnt in mistake_counts.most_common(5)
    ]

    # Pacing & accuracy per subject
    by_subject: dict[str, list[Attempt]] = defaultdict(list)
    for a in all_primary:
        sk = skill_map.get(a.skill_id)
        if sk:
            by_subject[sk.subject].append(a)

    subject_pacing: list[SubjectPacingDTO] = []
    for subj in ("maths", "english", "vr", "nvr"):
        items = by_subject.get(subj, [])
        if items:
            avg_ms = int(sum(x.time_ms for x in items) / len(items))
            acc = round(100.0 * sum(1 for x in items if x.is_correct) / len(items), 1)
        else:
            avg_ms = 0
            acc = 0.0
        subject_pacing.append(
            SubjectPacingDTO(
                subject=subj,
                avg_time_ms=avg_ms,
                attempts_count=len(items),
                accuracy_pct=acc,
            )
        )

    sessions_rows = list(
        db.exec(select(PracticeSession).order_by(PracticeSession.started_at.desc()).limit(10)).all()
    )
    recent_sessions = [build_session_response(db, s, include_snapshots=False) for s in sessions_rows]

    recent_attempts: list[AttemptSummary] = []
    for a in all_primary[:25]:
        sk = skill_map.get(a.skill_id)
        snap = json.loads(a.question_snapshot_json)
        recent_attempts.append(
            AttemptSummary(
                id=a.id,
                question_id=a.question_id,
                skill_id=a.skill_id,
                skill_title=sk.title if sk else a.skill_id,
                subject=sk.subject if sk else "maths",
                difficulty=a.difficulty,
                learner_response=a.learner_response,
                correct_answer=snap.get("answer"),
                is_correct=a.is_correct,
                is_retry=a.is_retry,
                distractor_tag=a.distractor_tag,
                distractor_label=get_distractor_label(a.distractor_tag),
                hints_used=a.hints_used,
                time_ms=a.time_ms,
                created_at=a.created_at,
            )
        )

    return ParentOverviewResponse(
        settings=learner_settings,
        skills=skills,
        top_mistakes=top_mistakes,
        subject_pacing=subject_pacing,
        recent_sessions=recent_sessions,
        recent_attempts=recent_attempts,
    )


@router.get("/attempts/{attempt_id}", response_model=AttemptReplayResponse)
def replay_attempt(
    attempt_id: str,
    _: None = Depends(require_parent_pin),
    db: Session = Depends(get_session),
) -> AttemptReplayResponse:
    attempt = db.get(Attempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail="Attempt not found")
    skill = db.get(Skill, attempt.skill_id)
    question_dict = json.loads(attempt.question_snapshot_json)
    return AttemptReplayResponse(
        id=attempt.id,
        session_id=attempt.session_id,
        skill_id=attempt.skill_id,
        skill_title=skill.title if skill else attempt.skill_id,
        subject=skill.subject if skill else "maths",
        difficulty=attempt.difficulty,
        year_band=attempt.year_band,
        learner_response=attempt.learner_response,
        is_correct=attempt.is_correct,
        is_retry=attempt.is_retry,
        distractor_tag=attempt.distractor_tag,
        distractor_label=get_distractor_label(attempt.distractor_tag),
        hints_used=attempt.hints_used,
        time_ms=attempt.time_ms,
        created_at=attempt.created_at,
        question=question_dict,
    )


@router.patch("/settings", response_model=LearnerSettingsDTO)
def update_settings(
    req: UpdateSettingsRequest,
    _: None = Depends(require_parent_pin),
    db: Session = Depends(get_session),
) -> LearnerSettingsDTO:
    seeded_bands = {s.year_band for s in db.exec(select(Skill)).all()}
    if req.active_year_band is not None and req.active_year_band not in seeded_bands:
        raise HTTPException(
            status_code=400,
            detail=f"Year band {req.active_year_band} is not seeded yet (available: {sorted(seeded_bands)}).",
        )

    row = db.get(LearnerSettings, 1)
    if row is None:
        row = LearnerSettings(id=1)
        db.add(row)

    if req.active_year_band is not None:
        row.active_year_band = req.active_year_band
    if req.exam_board_focus is not None:
        row.exam_board_focus = req.exam_board_focus
    if req.difficulty_cap is not None:
        row.difficulty_cap = req.difficulty_cap
    if req.daily_target is not None:
        row.daily_target = req.daily_target
    row.updated_at = utc_now()

    db.commit()
    return get_settings(db)


@router.post("/reset")
def reset_mastery(
    req: ResetMasteryRequest,
    _: None = Depends(require_parent_pin),
    db: Session = Depends(get_session),
) -> dict:
    now = utc_now()
    if req.scope == "skill":
        if not req.skill_id:
            raise HTTPException(status_code=400, detail="skill_id is required when scope='skill'")
        mastery = db.get(SkillMastery, req.skill_id)
        if mastery is None:
            raise HTTPException(status_code=404, detail="Skill mastery record not found")
        mastery.mastery_score = 0.30
        mastery.streak = 0
        mastery.attempts_count = 0
        mastery.next_review_at = now
        mastery.updated_at = now
        db.commit()
        return {"reset": "skill", "skill_id": req.skill_id}

    rows = list(db.exec(select(SkillMastery)).all())
    for m in rows:
        m.mastery_score = 0.30
        m.streak = 0
        m.attempts_count = 0
        m.next_review_at = now
        m.updated_at = now
    db.commit()
    return {"reset": "all", "count": len(rows)}

