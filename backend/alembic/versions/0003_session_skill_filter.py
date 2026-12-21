"""Add optional skill_filter to sessions for MTC and focused single-skill drills

Revision ID: 0003_session_skill_filter
Revises: 0002_hints_given
Create Date: 2026-12-21
"""
import sqlalchemy as sa
from alembic import op

revision = "0003_session_skill_filter"
down_revision = "0002_hints_given"
branch_labels = None
depends_on = None


def _has_column(table: str, column: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return any(c["name"] == column for c in insp.get_columns(table))


def upgrade() -> None:
    if not _has_column("sessions", "skill_filter"):
        with op.batch_alter_table("sessions") as batch:
            batch.add_column(sa.Column("skill_filter", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("sessions") as batch:
        batch.drop_column("skill_filter")
