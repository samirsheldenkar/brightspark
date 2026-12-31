import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import func, update
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.config import settings
from app.db.database import get_session
from app.db.models import Account, Invite, Learner, utc_now
from app.db.seed import ensure_learner_mastery
from app.deps import (
    APP_SESSION_COOKIE,
    AuthContext,
    account_to_dto,
    create_user_session,
    get_owned_learner_or_404,
    learner_to_dto,
    list_account_learners,
    require_auth_context,
    resolve_app_auth,
    revoke_user_session,
)
from app.schemas.api import (
    AuthStatusResponse,
    LearnerDTO,
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    SelectLearnerRequest,
)
from app.security import (
    burn_secret_check,
    client_key,
    hash_secret,
    password_problem,
    pin_problem,
    raise_too_many,
    request_is_https,
    verify_secret,
)

router = APIRouter(prefix="/api", tags=["auth"])

REGISTER_THROTTLE_ID = "@register"
EMAIL_TAKEN = "An account with that email already exists."


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def _set_session_cookie(request: Request, response: Response, raw_token: str) -> None:
    response.set_cookie(
        key=APP_SESSION_COOKIE,
        value=raw_token,
        max_age=settings.app_session_ttl_seconds,
        httponly=True,
        samesite="lax",
        secure=request_is_https(request),
        path="/",
    )


def _username_required(db: Session) -> bool:
    account_count = db.exec(select(func.count()).select_from(Account)).one()
    return account_count > 1 or bool((settings.app_username or settings.admin_email).strip())


@router.get("/auth/status", response_model=AuthStatusResponse)
def auth_status(request: Request, db: Session = Depends(get_session)) -> AuthStatusResponse:
    ctx = resolve_app_auth(request, db)
    if ctx is None:
        return AuthStatusResponse(
            authenticated=False,
            username_required=_username_required(db),
        )
    learners = [learner_to_dto(lr) for lr in list_account_learners(db, ctx.account.id)]
    return AuthStatusResponse(
        authenticated=True,
        username_required=_username_required(db),
        account=account_to_dto(ctx.account),
        active_learner_id=ctx.learner.id,
        learners=learners,
    )


@router.post("/auth/login", response_model=LoginResponse)
def login(
    req: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_session),
) -> LoginResponse:
    throttle = request.app.state.app_login_guard
    ip = client_key(request)
    identifier = (req.email or req.username or "").strip().lower()
    wait = throttle.retry_after(ip, identifier)
    if wait is not None:
        raise_too_many(
            wait, f"Too many wrong sign-in attempts. Try again in {int(wait // 60) + 1} minute(s)."
        )

    account: Account | None = None
    if identifier:
        account = db.exec(select(Account).where(Account.email == identifier)).first()
    elif not _username_required(db):
        accounts = list(db.exec(select(Account)).all())
        if len(accounts) == 1:
            account = accounts[0]

    password = req.password.strip()
    if account is None:
        burn_secret_check(password)
    if account is None or not verify_secret(password, account.password_hash):
        throttle.record_failure(ip, identifier)
        raise HTTPException(status_code=401, detail="Incorrect sign-in details.")

    throttle.record_success(ip, identifier)
    learners = list_account_learners(db, account.id)
    active_learner_id = learners[0].id if learners else None
    raw_token = create_user_session(
        db,
        account_id=account.id,
        kind="app",
        ttl_seconds=settings.app_session_ttl_seconds,
        active_learner_id=active_learner_id,
    )
    _set_session_cookie(request, response, raw_token)
    return LoginResponse(
        authenticated=True,
        expires_in=settings.app_session_ttl_seconds,
        account=account_to_dto(account),
        active_learner_id=active_learner_id,
        learners=[learner_to_dto(lr) for lr in learners],
    )


@router.post("/auth/register", response_model=LoginResponse)
def register_with_invite(
    req: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_session),
) -> LoginResponse:
    throttle = request.app.state.app_login_guard
    ip = client_key(request)
    wait = throttle.retry_after(ip, REGISTER_THROTTLE_ID)
    if wait is not None:
        raise_too_many(
            wait, f"Too many attempts. Try again in {int(wait // 60) + 1} minute(s)."
        )

    if settings.multi_family_problem() is not None:
        raise HTTPException(
            status_code=503,
            detail="Registration is not available right now. Ask the person who invited you.",
        )

    email = req.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    pw = req.password.strip()
    problem = password_problem(pw)
    if problem:
        raise HTTPException(status_code=400, detail=problem)

    pin = req.parent_pin.strip()
    problem = pin_problem(pin)
    if problem:
        raise HTTPException(status_code=400, detail=problem)

    code = req.invite_code.strip().upper()
    invite = db.get(Invite, code)
    now = utc_now()
    if invite is None:
        throttle.record_failure(ip, REGISTER_THROTTLE_ID)
        raise HTTPException(status_code=400, detail="Invalid or expired invite code.")
    if invite.expires_at is not None and _ensure_utc(invite.expires_at) <= now:
        throttle.record_failure(ip, REGISTER_THROTTLE_ID)
        raise HTTPException(status_code=400, detail="This invite code has expired.")
    if invite.uses_count >= invite.max_uses:
        throttle.record_failure(ip, REGISTER_THROTTLE_ID)
        raise HTTPException(status_code=400, detail="This invite code has already been used.")

    if db.exec(select(Account).where(Account.email == email)).first() is not None:
        throttle.record_failure(ip, REGISTER_THROTTLE_ID)
        raise HTTPException(status_code=409, detail=EMAIL_TAKEN)

    # Atomically claim one invite slot
    claimed = db.execute(
        update(Invite)
        .where(Invite.code == code, Invite.uses_count < Invite.max_uses)
        .values(uses_count=Invite.uses_count + 1)
    )
    if claimed.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=400, detail="This invite code has already been used.")

    try:
        account = Account(
            id=str(uuid.uuid4()),
            email=email,
            display_name=req.display_name.strip() or "Family Account",
            password_hash=hash_secret(pw),
            parent_pin_hash=hash_secret(pin),
            is_admin=False,
            created_at=now,
        )
        db.add(account)
        db.flush()

        inv_row = db.get(Invite, code)
        if inv_row is not None:
            inv_row.used_by_account_id = account.id

        learner = Learner(
            id=str(uuid.uuid4()),
            account_id=account.id,
            name=req.learner_name.strip() or "Learner 1",
            avatar_color=req.avatar_color,
            created_at=now,
            updated_at=now,
        )
        db.add(learner)
        db.flush()
        ensure_learner_mastery(db, learner.id)
        db.commit()
    except IntegrityError:
        # A concurrent registration took the same email between the check above and the insert;
        # rolling back also releases the claimed invite slot.
        db.rollback()
        raise HTTPException(status_code=409, detail=EMAIL_TAKEN) from None

    throttle.record_success(ip, REGISTER_THROTTLE_ID)
    raw_token = create_user_session(
        db,
        account_id=account.id,
        kind="app",
        ttl_seconds=settings.app_session_ttl_seconds,
        active_learner_id=learner.id,
    )
    _set_session_cookie(request, response, raw_token)
    return LoginResponse(
        authenticated=True,
        expires_in=settings.app_session_ttl_seconds,
        account=account_to_dto(account),
        active_learner_id=learner.id,
        learners=[learner_to_dto(learner)],
    )


@router.post("/auth/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_session),
) -> dict:
    raw = request.cookies.get(APP_SESSION_COOKIE)
    if raw:
        revoke_user_session(db, raw)
    response.delete_cookie(key=APP_SESSION_COOKIE, path="/")
    return {"logged_out": True}


@router.get("/learners", response_model=list[LearnerDTO])
def list_my_learners(
    ctx: AuthContext = Depends(require_auth_context),
    db: Session = Depends(get_session),
) -> list[LearnerDTO]:
    return [learner_to_dto(lr) for lr in list_account_learners(db, ctx.account.id)]


@router.post("/learners/select", response_model=LearnerDTO)
def select_active_learner(
    req: SelectLearnerRequest,
    ctx: AuthContext = Depends(require_auth_context),
    db: Session = Depends(get_session),
) -> LearnerDTO:
    learner = get_owned_learner_or_404(db, req.learner_id, ctx)
    ctx.user_session.active_learner_id = learner.id
    db.add(ctx.user_session)
    db.commit()
    return learner_to_dto(learner)
