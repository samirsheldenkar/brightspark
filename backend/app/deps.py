import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fastapi import Depends, Header, HTTPException, Request
from sqlmodel import Session, delete, select

from app.db.database import get_session
from app.db.models import Account, Learner, PracticeSession, UserSession, utc_now
from app.schemas.api import AccountDTO, LearnerDTO
from app.security import hash_token

APP_SESSION_COOKIE = "brightspark_session"


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


@dataclass
class AuthContext:
    account: Account
    user_session: UserSession
    learner: Learner


def account_to_dto(acc: Account) -> AccountDTO:
    return AccountDTO(
        id=acc.id,
        email=acc.email,
        display_name=acc.display_name,
        is_admin=acc.is_admin,
    )


def learner_to_dto(learner: Learner) -> LearnerDTO:
    return LearnerDTO(
        id=learner.id,
        name=learner.name,
        avatar_color=learner.avatar_color,
        active_year_band=learner.active_year_band,
        exam_board_focus=learner.exam_board_focus,
        difficulty_cap=learner.difficulty_cap,
        daily_target=learner.daily_target,
    )


def list_account_learners(db: Session, account_id: str) -> list[Learner]:
    return list(
        db.exec(
            select(Learner)
            .where(Learner.account_id == account_id)
            .order_by(Learner.created_at.asc(), Learner.id.asc())
        ).all()
    )


def create_user_session(
    db: Session,
    account_id: str,
    kind: str,
    ttl_seconds: int,
    active_learner_id: str | None = None,
    app_session_hash: str | None = None,
) -> str:
    """Create a persistent DB-backed session token (stored as SHA-256 hash).

    Parent tokens carry the hash of the app session that unlocked them, so they die with it.
    """
    now = utc_now()
    # Prune expired tokens for this account
    db.exec(
        delete(UserSession).where(
            UserSession.account_id == account_id,
            UserSession.expires_at <= now,
        )
    )
    raw_token = secrets.token_urlsafe(32)
    db.add(
        UserSession(
            token_hash=hash_token(raw_token),
            account_id=account_id,
            active_learner_id=active_learner_id,
            kind=kind,
            app_session_hash=app_session_hash,
            expires_at=now + timedelta(seconds=ttl_seconds),
            created_at=now,
        )
    )
    db.commit()
    return raw_token


def revoke_user_session(db: Session, raw_token: str) -> None:
    token_hash = hash_token(raw_token)
    db.exec(delete(UserSession).where(UserSession.app_session_hash == token_hash))
    db.exec(delete(UserSession).where(UserSession.token_hash == token_hash))
    db.commit()


def revoke_account_sessions(
    db: Session,
    account_id: str,
    kinds: tuple[str, ...] = ("app", "parent"),
    keep_hashes: tuple[str, ...] = (),
) -> None:
    """Delete an account's sessions of the given kinds, except the ones listed in keep_hashes."""
    stmt = delete(UserSession).where(
        UserSession.account_id == account_id, UserSession.kind.in_(kinds)
    )
    if keep_hashes:
        stmt = stmt.where(UserSession.token_hash.not_in(keep_hashes))
    db.exec(stmt)
    db.commit()

def _bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def resolve_app_auth(request: Request, db: Session) -> AuthContext | None:
    raw = request.cookies.get(APP_SESSION_COOKIE)
    if not raw:
        return None
    us = db.get(UserSession, hash_token(raw))
    if us is None or us.kind != "app":
        return None
    if _ensure_utc(us.expires_at) <= utc_now():
        db.delete(us)
        db.commit()
        return None
    account = db.get(Account, us.account_id)
    if account is None:
        return None

    learner: Learner | None = None
    if us.active_learner_id:
        candidate = db.get(Learner, us.active_learner_id)
        if candidate is not None and candidate.account_id == account.id:
            learner = candidate
    if learner is None:
        learners = list_account_learners(db, account.id)
        if not learners:
            return None
        learner = learners[0]
        us.active_learner_id = learner.id
        db.add(us)
        db.commit()
        db.refresh(us)

    return AuthContext(account=account, user_session=us, learner=learner)


def require_auth_context(
    request: Request, db: Session = Depends(get_session)
) -> AuthContext:
    ctx = resolve_app_auth(request, db)
    if ctx is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return ctx


def require_parent_context(
    ctx: AuthContext = Depends(require_auth_context),
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_session),
) -> tuple[AuthContext, str]:
    raw_token = _bearer_token(authorization)
    if raw_token is None:
        raise HTTPException(status_code=401, detail="Parent session expired. Enter your PIN again.")
    ps_tok = db.get(UserSession, hash_token(raw_token))
    if (
        ps_tok is None
        or ps_tok.kind != "parent"
        or ps_tok.account_id != ctx.account.id
        or ps_tok.app_session_hash != ctx.user_session.token_hash
        or _ensure_utc(ps_tok.expires_at) <= utc_now()
    ):
        if ps_tok is not None and _ensure_utc(ps_tok.expires_at) <= utc_now():
            db.delete(ps_tok)
            db.commit()
        raise HTTPException(status_code=401, detail="Parent session expired. Enter your PIN again.")
    return ctx, raw_token


def get_owned_learner_or_404(
    db: Session, learner_id: str | None, ctx: AuthContext
) -> Learner:
    if not learner_id:
        return ctx.learner
    learner = db.get(Learner, learner_id)
    if learner is None or learner.account_id != ctx.account.id:
        raise HTTPException(status_code=404, detail="Learner not found")
    return learner


def get_learner_session_or_404(
    db: Session, session_id: str, ctx: AuthContext
) -> PracticeSession:
    """A practice session owned by the active learner; siblings' sessions are treated as missing."""
    row = db.exec(
        select(PracticeSession)
        .join(Learner, Learner.id == PracticeSession.learner_id)
        .where(
            PracticeSession.id == session_id,
            PracticeSession.learner_id == ctx.learner.id,
            Learner.account_id == ctx.account.id,
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return row
