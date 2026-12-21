"""Track hints served per question on the server

Revision ID: 0002_hints_given
Revises: 0001_initial
Create Date: 2026-12-20
"""
import sqlalchemy as sa

from alembic import op

revision = "0002_hints_given"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def _has_column(table: str, column: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return any(c["name"] == column for c in insp.get_columns(table))


def upgrade() -> None:
    if not _has_column("pending_questions", "hints_given"):
        with op.batch_alter_table("pending_questions") as batch:
            batch.add_column(
                sa.Column("hints_given", sa.Integer(), nullable=False, server_default="0")
            )


def downgrade() -> None:
    with op.batch_alter_table("pending_questions") as batch:
        batch.drop_column("hints_given")
