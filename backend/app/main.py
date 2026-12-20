from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session

from app.config import settings
from app.db.database import engine, init_db
from app.db.seed import seed_database
from app.generators import list_generators  # ensures all generators are registered
from app.routers import chat, health, parent, sessions


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db(engine)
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

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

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
