from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session

from app.config import settings
from app.db.database import engine, run_migrations
from app.db.seed import seed_database
from app.generators import list_generators  # ensures all generators are registered
from app.routers import auth, chat, health, parent, sessions
from app.routers.auth import is_authenticated
from app.security import PinGuard, SlidingWindowLimiter, TokenStore

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; "
    "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)
# Swagger UI loads its assets from a CDN, so it is exempt from the strict policy.
CSP_EXEMPT_PREFIXES = ("/docs", "/redoc", "/openapi.json")
PUBLIC_API_PATHS = frozenset({
    "/api/health",
    "/api/auth/status",
    "/api/auth/login",
    "/api/auth/logout",
})


@asynccontextmanager
async def lifespan(_app: FastAPI):
    problem = settings.parent_pin_problem() or settings.app_password_problem()
    if problem:
        raise RuntimeError(f"Refusing to start: {problem}")
    run_migrations()
    _ = list_generators()
    with Session(engine) as db:
        seed_database(db)
    yield


def create_app() -> FastAPI:
    application = FastAPI(
        title="BrightSpark 11+ (Year 4)",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.state.chat_limiter = SlidingWindowLimiter(
        limit=settings.chat_rate_limit_per_minute, window_seconds=60
    )
    application.state.pin_guard = PinGuard(
        max_failures=settings.parent_pin_max_failures,
        lockout_seconds=settings.parent_pin_lockout_seconds,
    )
    application.state.parent_tokens = TokenStore(ttl_seconds=settings.parent_token_ttl_seconds)
    application.state.app_login_guard = PinGuard(
        max_failures=settings.app_login_max_failures,
        lockout_seconds=settings.app_login_lockout_seconds,
    )
    application.state.app_tokens = TokenStore(ttl_seconds=settings.app_session_ttl_seconds)

    # Registered before security_headers so Starlette runs security_headers outermost (even on 401s).
    @application.middleware("http")
    async def require_app_session(request: Request, call_next):
        path = request.url.path
        if path.startswith("/api/") and path not in PUBLIC_API_PATHS:
            if not is_authenticated(request):
                return JSONResponse(status_code=401, content={"detail": "Authentication required."})
        return await call_next(request)

    @application.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("X-Frame-Options", "DENY")
        if not request.url.path.startswith(CSP_EXEMPT_PREFIXES):
            response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        return response

    application.include_router(auth.router)
    application.include_router(health.router)
    application.include_router(sessions.router)
    application.include_router(chat.router)
    application.include_router(parent.router)

    dist_dir = Path(settings.frontend_dist_dir)
    if (dist_dir / "assets").is_dir():
        application.mount("/assets", StaticFiles(directory=dist_dir / "assets"), name="assets")

    @application.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="API route not found")
        resolved_dist = Path(settings.frontend_dist_dir).resolve()
        if not resolved_dist.is_dir():
            raise HTTPException(status_code=404, detail="Frontend build not found")
        if full_path:
            candidate = (resolved_dist / full_path).resolve()
            if candidate.is_relative_to(resolved_dist) and candidate.is_file():
                return FileResponse(candidate)
        index_file = resolved_dist / "index.html"
        if index_file.is_file():
            return FileResponse(
                index_file,
                headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
            )
        raise HTTPException(status_code=404, detail="Frontend index.html not found")

    return application


app = create_app()
