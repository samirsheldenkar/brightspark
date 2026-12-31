"""Bind each parent token to the app session that unlocked it, so signing out ends both

Revision ID: 0006_parent_token_binding
Revises: 0005_multi_user_accounts
Create Date: 2026-12-31
"""
import sqlalchemy as sa

from alembic import op

revision = "0006_parent_token_binding"
down_revision = "0005_multi_user_accounts"
branch_labels = None
depends_on = None


def _has_column(table: str, column: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return any(c["name"] == column for c in insp.get_columns(table))


def upgrade() -> None:
    if not _has_column("user_sessions", "app_session_hash"):
        with op.batch_alter_table("user_sessions") as batch:
            batch.add_column(sa.Column("app_session_hash", sa.Text(), nullable=True))
            batch.create_index("ix_user_sessions_app_session_hash", ["app_session_hash"])
    # Parent tokens issued before this revision are not bound to any app session.
    op.get_bind().execute(sa.text("DELETE FROM user_sessions WHERE kind = 'parent'"))


def downgrade() -> None:
    with op.batch_alter_table("user_sessions") as batch:
        batch.drop_index("ix_user_sessions_app_session_hash")
        batch.drop_column("app_session_hash")
