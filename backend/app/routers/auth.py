from fastapi import APIRouter, HTTPException, Request, Response

from app.config import settings
from app.schemas.api import AuthStatusResponse, LoginRequest, LoginResponse
from app.security import client_key, pin_matches, raise_too_many

router = APIRouter(prefix="/api/auth", tags=["auth"])

APP_SESSION_COOKIE = "brightspark_session"


def _is_https(request: Request) -> bool:
    proto = request.headers.get("x-forwarded-proto", "")
    return request.url.scheme == "https" or proto.split(",")[0].strip().lower() == "https"


def is_authenticated(request: Request) -> bool:
    token = request.cookies.get(APP_SESSION_COOKIE)
    return bool(token and request.app.state.app_tokens.is_valid(token))


@router.get("/status", response_model=AuthStatusResponse)
def auth_status(request: Request) -> AuthStatusResponse:
    return AuthStatusResponse(
        authenticated=is_authenticated(request),
        username_required=bool((settings.app_username or "").strip()),
    )


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest, request: Request, response: Response) -> LoginResponse:
    guard = request.app.state.app_login_guard
    key = client_key(request)
    wait = guard.retry_after(key)
    if wait is not None:
        raise_too_many(
            wait, f"Too many wrong sign-in attempts. Try again in {int(wait // 60) + 1} minute(s)."
        )

    expected_user = (settings.app_username or "").strip()
    expected_pass = settings.effective_app_password
    user_ok = (not expected_user) or pin_matches(req.username.strip(), expected_user)
    pass_ok = pin_matches(req.password.strip(), expected_pass)

    if not (user_ok and pass_ok):
        guard.record_failure(key)
        raise HTTPException(status_code=401, detail="Incorrect sign-in details.")

    guard.record_success(key)
    token = request.app.state.app_tokens.issue()
    response.set_cookie(
        key=APP_SESSION_COOKIE,
        value=token,
        max_age=settings.app_session_ttl_seconds,
        httponly=True,
        samesite="lax",
        secure=_is_https(request),
        path="/",
    )
    return LoginResponse(authenticated=True, expires_in=settings.app_session_ttl_seconds)


@router.post("/logout")
def logout(request: Request, response: Response) -> dict:
    token = request.cookies.get(APP_SESSION_COOKIE)
    if token:
        request.app.state.app_tokens.revoke(token)
    response.delete_cookie(key=APP_SESSION_COOKIE, path="/")
    return {"logged_out": True}
