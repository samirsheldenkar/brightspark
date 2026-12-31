import json
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from sqlalchemy import case, func
from sqlmodel import Session, delete, select

from app.config import settings
from app.db.database import get_session
from app.db.models import (
    Attempt,
    ChatMessage,
    Invite,
    Learner,
    PendingQuestion,
    PracticeSession,
    Skill,
    SkillMastery,
    UserSession,
    utc_now,
)
from app.db.seed import ensure_learner_mastery
from app.deps import (
    AuthContext,
    account_to_dto,
    create_user_session,
    get_owned_learner_or_404,
    learner_to_dto,
    list_account_learners,
    require_auth_context,
    require_parent_context,
    revoke_account_sessions,
    revoke_user_session,
)
from app.generators import get_distractor_label
from app.routers.health import learner_settings_dto, list_learner_skills
from app.routers.sessions import build_session_response
from app.schemas.api import (
    AttemptReplayResponse,
    AttemptSummary,
    ChangePasswordRequest,
    ChangePinRequest,
    CreateInviteRequest,
    CreateLearnerRequest,
    InviteDTO,
    LearnerDTO,
    LearnerSettingsDTO,
    ParentOverviewResponse,
    ParentVerifyResponse,
    RecurringMistakeDTO,
    ResetMasteryRequest,
    SubjectPacingDTO,
    UpdateLearnerRequest,
    UpdateSettingsRequest,
)
from app.security import (
    client_key,
    generate_invite_code,
    hash_secret,
    hash_token,
    password_problem,
    pin_problem,
    raise_too_many,
    verify_secret,
)

router = APIRouter(prefix="/api/parent", tags=["parent"])

SUBJECTS = ("maths", "english", "vr", "nvr")


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def _invite_to_dto(inv: Invite, now: datetime) -> InviteDTO:
    not_expired = inv.expires_at is None or _ensure_utc(inv.expires_at) > now
    return InviteDTO(
        code=inv.code,
        note=inv.note,
        max_uses=inv.max_uses,
        uses_count=inv.uses_count,
        expires_at=inv.expires_at,
        created_at=inv.created_at,
        is_active=not_expired and inv.uses_count < inv.max_uses,
    )


@router.post("/verify", response_model=ParentVerifyResponse)
def verify_pin(
    request: Request,
    x_parent_pin: str | None = Header(default=None),
    ctx: AuthContext = Depends(require_auth_context),
    db: Session = Depends(get_session),
) -> ParentVerifyResponse:
    guard = request.app.state.pin_guard
    key = f"{ctx.account.id}:{client_key(request)}"
    wait = guard.retry_after(key)
    if wait is not None:
        raise_too_many(wait, f"Too many wrong PINs. Try again in {int(wait // 60) + 1} minute(s).")
    if not x_parent_pin or not verify_secret(x_parent_pin.strip(), ctx.account.parent_pin_hash):
        guard.record_failure(key)
        raise HTTPException(status_code=401, detail="Incorrect PIN.")
    guard.record_success(key)
    token = create_user_session(
        db,
        account_id=ctx.account.id,
        kind="parent",
        ttl_seconds=settings.parent_token_ttl_seconds,
        app_session_hash=ctx.user_session.token_hash,
    )
    return ParentVerifyResponse(
        verified=True, token=token, expires_in=settings.parent_token_ttl_seconds
    )


@router.post("/logout")
def logout(
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> dict:
    _, raw_token = parent_ctx
    revoke_user_session(db, raw_token)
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
    learner_id: str | None = Query(default=None),
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> ParentOverviewResponse:
    ctx, _ = parent_ctx
    learner = get_owned_learner_or_404(db, learner_id, ctx)
    learners = [learner_to_dto(lr) for lr in list_account_learners(db, ctx.account.id)]

    learner_settings = learner_settings_dto(db, learner)
    skills = list_learner_skills(db, learner.id, year_band=None, subject=None)
    skill_rows = {s.id: s for s in db.exec(select(Skill)).all()}
    primary = (Attempt.is_retry == False) & (Attempt.learner_id == learner.id)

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
        db.exec(
            select(PracticeSession)
            .where(PracticeSession.learner_id == learner.id)
            .order_by(PracticeSession.started_at.desc())
            .limit(10)
        ).all()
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
        account=account_to_dto(ctx.account),
        active_learner=learner_to_dto(learner),
        learners=learners,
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
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> AttemptReplayResponse:
    ctx, _ = parent_ctx
    attempt = db.exec(
        select(Attempt)
        .join(Learner, Learner.id == Attempt.learner_id)
        .where(Attempt.id == attempt_id, Learner.account_id == ctx.account.id)
    ).first()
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
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> LearnerSettingsDTO:
    ctx, _ = parent_ctx
    seeded_bands = set(db.exec(select(Skill.year_band).distinct()).all())
    if req.active_year_band is not None and req.active_year_band not in seeded_bands:
        raise HTTPException(
            status_code=400,
            detail=f"Year band {req.active_year_band} is not seeded yet (available: {sorted(seeded_bands)}).",
        )

    learner = get_owned_learner_or_404(db, req.learner_id, ctx)
    if req.active_year_band is not None:
        learner.active_year_band = req.active_year_band
    if req.exam_board_focus is not None:
        learner.exam_board_focus = req.exam_board_focus
    if req.difficulty_cap is not None:
        learner.difficulty_cap = req.difficulty_cap
    if req.daily_target is not None:
        learner.daily_target = req.daily_target
    learner.updated_at = utc_now()

    db.add(learner)
    db.commit()
    db.refresh(learner)
    return learner_settings_dto(db, learner)


@router.post("/reset")
def reset_mastery(
    req: ResetMasteryRequest,
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> dict:
    ctx, _ = parent_ctx
    learner = get_owned_learner_or_404(db, req.learner_id, ctx)
    now = utc_now()
    if req.scope == "skill":
        if not req.skill_id:
            raise HTTPException(status_code=400, detail="skill_id is required when scope='skill'")
        mastery = db.get(SkillMastery, (learner.id, req.skill_id))
        if mastery is None:
            raise HTTPException(status_code=404, detail="Skill mastery record not found")
        mastery.mastery_score = 0.30
        mastery.streak = 0
        mastery.attempts_count = 0
        mastery.next_review_at = now
        mastery.updated_at = now
        db.commit()
        return {"reset": "skill", "learner_id": learner.id, "skill_id": req.skill_id}

    rows = list(
        db.exec(select(SkillMastery).where(SkillMastery.learner_id == learner.id)).all()
    )
    for m in rows:
        m.mastery_score = 0.30
        m.streak = 0
        m.attempts_count = 0
        m.next_review_at = now
        m.updated_at = now
    db.commit()
    return {"reset": "all", "learner_id": learner.id, "count": len(rows)}


# ---------------- LEARNER PROFILE MANAGEMENT ----------------


@router.post("/learners", response_model=LearnerDTO)
def create_learner(
    req: CreateLearnerRequest,
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> LearnerDTO:
    ctx, _ = parent_ctx
    seeded_bands = set(db.exec(select(Skill.year_band).distinct()).all())
    if req.active_year_band not in seeded_bands:
        raise HTTPException(
            status_code=400,
            detail=f"Year band {req.active_year_band} is not seeded yet (available: {sorted(seeded_bands)}).",
        )
    existing = list_account_learners(db, ctx.account.id)
    if len(existing) >= 8:
        raise HTTPException(status_code=400, detail="Maximum of 8 learner profiles per family account.")

    now = utc_now()
    learner = Learner(
        id=str(uuid.uuid4()),
        account_id=ctx.account.id,
        name=req.name.strip(),
        avatar_color=req.avatar_color,
        active_year_band=req.active_year_band,
        exam_board_focus=req.exam_board_focus,
        difficulty_cap=req.difficulty_cap,
        daily_target=req.daily_target,
        created_at=now,
        updated_at=now,
    )
    db.add(learner)
    db.flush()
    ensure_learner_mastery(db, learner.id)
    db.commit()
    db.refresh(learner)
    return learner_to_dto(learner)


@router.patch("/learners/{learner_id}", response_model=LearnerDTO)
def update_learner(
    learner_id: str,
    req: UpdateLearnerRequest,
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> LearnerDTO:
    ctx, _ = parent_ctx
    learner = get_owned_learner_or_404(db, learner_id, ctx)
    if req.name is not None:
        learner.name = req.name.strip()
    if req.avatar_color is not None:
        learner.avatar_color = req.avatar_color
    if req.active_year_band is not None:
        seeded_bands = set(db.exec(select(Skill.year_band).distinct()).all())
        if req.active_year_band not in seeded_bands:
            raise HTTPException(status_code=400, detail=f"Year band {req.active_year_band} is not seeded yet.")
        learner.active_year_band = req.active_year_band
    if req.exam_board_focus is not None:
        learner.exam_board_focus = req.exam_board_focus
    if req.difficulty_cap is not None:
        learner.difficulty_cap = req.difficulty_cap
    if req.daily_target is not None:
        learner.daily_target = req.daily_target
    learner.updated_at = utc_now()
    db.add(learner)
    db.commit()
    db.refresh(learner)
    return learner_to_dto(learner)


@router.delete("/learners/{learner_id}")
def delete_learner(
    learner_id: str,
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> dict:
    ctx, _ = parent_ctx
    learner = get_owned_learner_or_404(db, learner_id, ctx)
    all_learners = list_account_learners(db, ctx.account.id)
    if len(all_learners) <= 1:
        raise HTTPException(status_code=400, detail="Cannot delete the last remaining learner profile.")
    fallback_learner = next(lr for lr in all_learners if lr.id != learner.id)

    # Re-point any active sessions using this learner to the fallback learner
    sessions_using = list(
        db.exec(select(UserSession).where(UserSession.active_learner_id == learner.id)).all()
    )
    for us in sessions_using:
        us.active_learner_id = fallback_learner.id
        db.add(us)

    # Cascade delete learner practice data in FK order
    session_ids = list(
        db.exec(select(PracticeSession.id).where(PracticeSession.learner_id == learner.id)).all()
    )
    if session_ids:
        db.exec(delete(ChatMessage).where(ChatMessage.session_id.in_(session_ids)))
        db.exec(delete(Attempt).where(Attempt.session_id.in_(session_ids)))
        db.exec(delete(PendingQuestion).where(PendingQuestion.session_id.in_(session_ids)))
        db.exec(delete(PracticeSession).where(PracticeSession.id.in_(session_ids)))
    db.exec(delete(Attempt).where(Attempt.learner_id == learner.id))
    db.exec(delete(SkillMastery).where(SkillMastery.learner_id == learner.id))
    db.delete(learner)
    db.commit()
    return {"deleted": learner_id, "fallback_learner_id": fallback_learner.id}


# ---------------- ADMIN INVITE CODE MANAGEMENT ----------------


@router.get("/invites", response_model=list[InviteDTO])
def list_invites(
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> list[InviteDTO]:
    ctx, _ = parent_ctx
    if not ctx.account.is_admin:
        raise HTTPException(status_code=403, detail="Only admin accounts can manage invite codes.")
    now = utc_now()
    rows = list(
        db.exec(
            select(Invite)
            .where(Invite.created_by_account_id == ctx.account.id)
            .order_by(Invite.created_at.desc())
        ).all()
    )
    return [_invite_to_dto(inv, now) for inv in rows]


@router.post("/invites", response_model=InviteDTO)
def create_invite(
    req: CreateInviteRequest,
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> InviteDTO:
    ctx, _ = parent_ctx
    if not ctx.account.is_admin:
        raise HTTPException(status_code=403, detail="Only admin accounts can create invite codes.")
    problem = settings.multi_family_problem()
    if problem:
        raise HTTPException(status_code=409, detail=f"Before inviting families: {problem}")
    now = utc_now()
    code = generate_invite_code()
    while db.get(Invite, code) is not None:
        code = generate_invite_code()
    expires_at = now + timedelta(days=req.expires_days) if req.expires_days else None
    inv = Invite(
        code=code,
        created_by_account_id=ctx.account.id,
        note=req.note.strip(),
        max_uses=req.max_uses,
        uses_count=0,
        expires_at=expires_at,
        created_at=now,
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return _invite_to_dto(inv, now)


@router.delete("/invites/{code}")
def delete_invite(
    code: str,
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> dict:
    ctx, _ = parent_ctx
    if not ctx.account.is_admin:
        raise HTTPException(status_code=403, detail="Only admin accounts can revoke invite codes.")
    inv = db.get(Invite, code.strip().upper())
    if inv is None or inv.created_by_account_id != ctx.account.id:
        raise HTTPException(status_code=404, detail="Invite code not found.")
    db.delete(inv)
    db.commit()
    return {"revoked": inv.code}


# ---------------- ACCOUNT CREDENTIALS ----------------


def _check_current_secret(
    request: Request, ctx: AuthContext, candidate: str, stored_hash: str, label: str
) -> None:
    guard = request.app.state.pin_guard
    key = f"{ctx.account.id}:{client_key(request)}"
    wait = guard.retry_after(key)
    if wait is not None:
        raise_too_many(wait, f"Too many wrong attempts. Try again in {int(wait // 60) + 1} minute(s).")
    if not verify_secret(candidate.strip(), stored_hash):
        guard.record_failure(key)
        # 400, not 401: the dashboard treats 401 as an expired parent session and locks itself.
        raise HTTPException(status_code=400, detail=f"Your current {label} is incorrect.")
    guard.record_success(key)


def _reject_admin_credential_change(ctx: AuthContext) -> None:
    if ctx.account.is_admin:
        raise HTTPException(
            status_code=403,
            detail="The admin password and PIN are set in .env (APP_PASSWORD, PARENT_PIN).",
        )


@router.post("/account/password")
def change_password(
    req: ChangePasswordRequest,
    request: Request,
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> dict:
    ctx, raw_parent_token = parent_ctx
    _reject_admin_credential_change(ctx)
    _check_current_secret(request, ctx, req.current_password, ctx.account.password_hash, "password")
    new_pw = req.new_password.strip()
    problem = password_problem(new_pw)
    if problem:
        raise HTTPException(status_code=400, detail=problem)
    ctx.account.password_hash = hash_secret(new_pw)
    db.add(ctx.account)
    db.commit()
    revoke_account_sessions(
        db,
        ctx.account.id,
        keep_hashes=(ctx.user_session.token_hash, hash_token(raw_parent_token)),
    )
    return {"changed": "password"}


@router.post("/account/pin")
def change_pin(
    req: ChangePinRequest,
    request: Request,
    parent_ctx: tuple[AuthContext, str] = Depends(require_parent_context),
    db: Session = Depends(get_session),
) -> dict:
    ctx, raw_parent_token = parent_ctx
    _reject_admin_credential_change(ctx)
    _check_current_secret(request, ctx, req.current_pin, ctx.account.parent_pin_hash, "PIN")
    new_pin = req.new_pin.strip()
    problem = pin_problem(new_pin)
    if problem:
        raise HTTPException(status_code=400, detail=problem)
    ctx.account.parent_pin_hash = hash_secret(new_pin)
    db.add(ctx.account)
    db.commit()
    revoke_account_sessions(
        db, ctx.account.id, kinds=("parent",), keep_hashes=(hash_token(raw_parent_token),)
    )
    return {"changed": "pin"}
