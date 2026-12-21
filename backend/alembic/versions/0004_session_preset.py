"""Record the session preset so the MTC rules (6 seconds per item) can be enforced

Revision ID: 0004_session_preset
Revises: 0003_session_skill_filter
Create Date: 2026-12-22
"""
import sqlalchemy as sa
from alembic import op

revision = "0004_session_preset"
down_revision = "0003_session_skill_filter"
branch_labels = None
depends_on = None


def _has_column(table: str, column: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return any(c["name"] == column for c in insp.get_columns(table))


def upgrade() -> None:
    if not _has_column("sessions", "preset"):
        with op.batch_alter_table("sessions") as batch:
            batch.add_column(
                sa.Column("preset", sa.Text(), nullable=False, server_default="standard")
            )


def downgrade() -> None:
    with op.batch_alter_table("sessions") as batch:
        batch.drop_column("preset")
