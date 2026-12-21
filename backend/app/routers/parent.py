import json
from datetime import timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy import case, func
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
    ParentVerifyResponse,
    RecurringMistakeDTO,
    ResetMasteryRequest,
    SubjectPacingDTO,
    UpdateSettingsRequest,
)
from app.security import client_key, pin_matches, raise_too_many

router = APIRouter(prefix="/api/parent", tags=["parent"])

SUBJECTS = ("maths", "english", "vr", "nvr")


def _bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def require_parent_token(
    request: Request, authorization: str | None = Header(default=None)
) -> str:
    token = _bearer_token(authorization)
    if token is None or not request.app.state.parent_tokens.is_valid(token):
        raise HTTPException(status_code=401, detail="Parent session expired. Enter your PIN again.")
    return token


@router.post("/verify", response_model=ParentVerifyResponse)
def verify_pin(
    request: Request, x_parent_pin: str | None = Header(default=None)
) -> ParentVerifyResponse:
    guard = request.app.state.pin_guard
    key = client_key(request)
    wait = guard.retry_after(key)
    if wait is not None:
        raise_too_many(wait, f"Too many wrong PINs. Try again in {int(wait // 60) + 1} minute(s).")
    if not x_parent_pin or not pin_matches(x_parent_pin.strip(), settings.parent_pin.strip()):
        guard.record_failure(key)
        raise HTTPException(status_code=401, detail="Incorrect PIN.")
    guard.record_success(key)
    token = request.app.state.parent_tokens.issue()
    return ParentVerifyResponse(
        verified=True, token=token, expires_in=settings.parent_token_ttl_seconds
    )


@router.post("/logout")
def logout(request: Request, token: str = Depends(require_parent_token)) -> dict:
    request.app.state.parent_tokens.revoke(token)
    return {"logged_out": True}


def _attempt_summary(a: Attempt, skill_map: dict[str, Skill]) -> AttemptSummary:
    sk = skill_map.get(a.skill_id)
    snap = json.loads(a.question_snapshot_json)
    return AttemptSummary(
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


@router.get("/overview", response_model=ParentOverviewResponse)
def parent_overview(
    _: str = Depends(require_parent_token),
    db: Session = Depends(get_session),
) -> ParentOverviewResponse:
    learner_settings = get_settings(db)
    skills = list_skills(year_band=None, subject=None, db=db)
    skill_rows = {s.id: s for s in db.exec(select(Skill)).all()}
    primary = Attempt.is_retry == False

    cutoff = utc_now() - timedelta(days=14)
    mistake_rows = db.exec(
        select(Attempt.distractor_tag, func.count(), func.min(Skill.subject))
        .join(Skill, Skill.id == Attempt.skill_id, isouter=True)
        .where(
            primary,
            Attempt.is_correct == False,
            Attempt.distractor_tag.is_not(None),
            Attempt.created_at >= cutoff,
        )
        .group_by(Attempt.distractor_tag)
        .order_by(func.count().desc(), Attempt.distractor_tag)
        .limit(5)
    ).all()
    top_mistakes = [
        RecurringMistakeDTO(
            distractor_tag=tag,
            label=get_distractor_label(tag) or tag,
            count=cnt,
            subject=subj,
        )
        for tag, cnt, subj in mistake_rows
    ]

    pacing_rows = db.exec(
        select(
            Skill.subject,
            func.count(),
            func.avg(Attempt.time_ms),
            func.sum(case((Attempt.is_correct == True, 1), else_=0)),
        )
        .join(Skill, Skill.id == Attempt.skill_id)
        .where(primary)
        .group_by(Skill.subject)
    ).all()
    pacing = {subj: (cnt, avg_ms, correct) for subj, cnt, avg_ms, correct in pacing_rows}
    subject_pacing: list[SubjectPacingDTO] = []
    for subj in SUBJECTS:
        cnt, avg_ms, correct = pacing.get(subj, (0, 0, 0))
        subject_pacing.append(
            SubjectPacingDTO(
                subject=subj,
                avg_time_ms=int(avg_ms or 0),
                attempts_count=cnt,
                accuracy_pct=round(100.0 * (correct or 0) / cnt, 1) if cnt else 0.0,
            )
        )

    sessions_rows = list(
        db.exec(select(PracticeSession).order_by(PracticeSession.started_at.desc()).limit(10)).all()
    )
    recent_sessions = [
        build_session_response(db, s, include_snapshots=False, skill_map=skill_rows)
        for s in sessions_rows
    ]

    recent_rows = db.exec(
        select(Attempt).where(primary).order_by(Attempt.created_at.desc()).limit(25)
    ).all()
    recent_attempts = [_attempt_summary(a, skill_rows) for a in recent_rows]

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
    _: str = Depends(require_parent_token),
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
    _: str = Depends(require_parent_token),
    db: Session = Depends(get_session),
) -> LearnerSettingsDTO:
    seeded_bands = set(db.exec(select(Skill.year_band).distinct()).all())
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
    _: str = Depends(require_parent_token),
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
