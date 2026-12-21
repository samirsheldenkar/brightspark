from logging.config import fileConfig

import sqlalchemy as sa
from alembic import context
from sqlalchemy import engine_from_config, pool
from sqlmodel import SQLModel

from app.config import settings
from app.db import models as _models  # noqa: F401
from app.db.database import _ensure_sqlite_dir

config = context.config
if config.config_file_name is not None and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name)

target_metadata = SQLModel.metadata


def get_url() -> str:
    return config.attributes.get("database_url") or settings.database_url


def _is_string_type(type_) -> bool:
    return isinstance(type_, sa.String) or isinstance(getattr(type_, "impl", None), sa.String)


def _compare_type(_ctx, _inspected_col, _metadata_col, inspected_type, metadata_type):
    # SQLite stores TEXT and VARCHAR identically; SQLModel's AutoString (a TypeDecorator over
    # String) vs the migration's Text is not a real schema difference.
    if _is_string_type(inspected_type) and _is_string_type(metadata_type):
        return False
    return None


def run_migrations_offline() -> None:
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=_compare_type,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    url = get_url()
    _ensure_sqlite_dir(url)
    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = url
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=_compare_type,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
