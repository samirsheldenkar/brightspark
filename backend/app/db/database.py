from collections.abc import Generator
from pathlib import Path

from sqlalchemy import event, inspect
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

from app.config import settings

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _ensure_sqlite_dir(database_url: str) -> None:
    if database_url.startswith("sqlite:///") and ":memory:" not in database_url:
        raw_path = database_url.removeprefix("sqlite:///")
        db_path = Path(raw_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)


def create_db_engine(database_url: str | None = None) -> Engine:
    url = database_url or settings.database_url
    _ensure_sqlite_dir(url)
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    eng = create_engine(url, connect_args=connect_args, echo=False)

    if url.startswith("sqlite"):
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragmas(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.execute("PRAGMA busy_timeout=5000;")
            cursor.close()

    return eng


engine = create_db_engine()


def init_db(target_engine: Engine | None = None) -> None:
    """Create tables directly from models. Only for tests and throwaway in-memory databases."""
    SQLModel.metadata.create_all(target_engine or engine)


def _alembic_config(database_url: str):
    from alembic.config import Config

    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.attributes["database_url"] = database_url
    # Keep uvicorn's logging intact when migrating from inside the app process.
    cfg.attributes["configure_logger"] = False
    return cfg


def run_migrations(database_url: str | None = None) -> None:
    """Bring the database schema to the latest Alembic revision.

    Databases created by the old startup path (create_all, no alembic_version table)
    are stamped at the initial revision first so their tables are not re-created.
    """
    from alembic import command

    url = database_url or settings.database_url
    _ensure_sqlite_dir(url)
    cfg = _alembic_config(url)
    probe = create_db_engine(url)
    try:
        insp = inspect(probe)
        legacy = not insp.has_table("alembic_version") and insp.has_table("sessions")
    finally:
        probe.dispose()
    if legacy:
        command.stamp(cfg, "0001_initial")
    command.upgrade(cfg, "head")


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
