"""Multi-user accounts, learner profiles, persistent sessions, invite codes, and per-learner mastery

Revision ID: 0005_multi_user_accounts
Revises: 0004_session_preset
Create Date: 2026-12-31
"""
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision = "0005_multi_user_accounts"
down_revision = "0004_session_preset"
branch_labels = None
depends_on = None

DEFAULT_ACCOUNT_ID = "00000000-0000-0000-0000-000000000001"
DEFAULT_LEARNER_ID = "00000000-0000-0000-0000-000000000002"


def _has_table(table: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return insp.has_table(table)


def _has_column(table: str, column: str) -> bool:
    insp = sa.inspect(op.get_bind())
    if not insp.has_table(table):
        return False
    return any(c["name"] == column for c in insp.get_columns(table))


def upgrade() -> None:
    bind = op.get_bind()
    now = datetime.now(UTC).replace(tzinfo=None)

    if not _has_table("accounts"):
        op.create_table(
            "accounts",
            sa.Column("id", sa.Text(), primary_key=True),
            sa.Column("email", sa.Text(), nullable=False),
            sa.Column("display_name", sa.Text(), nullable=False, server_default="Family Account"),
            sa.Column("password_hash", sa.Text(), nullable=False, server_default=""),
            sa.Column("parent_pin_hash", sa.Text(), nullable=False, server_default=""),
            sa.Column("is_admin", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_accounts_email", "accounts", ["email"], unique=True)

    if not _has_table("invites"):
        op.create_table(
            "invites",
            sa.Column("code", sa.Text(), primary_key=True),
            sa.Column(
                "created_by_account_id",
                sa.Text(),
                sa.ForeignKey("accounts.id"),
                nullable=False,
            ),
            sa.Column("note", sa.Text(), nullable=False, server_default=""),
            sa.Column("max_uses", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("uses_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("expires_at", sa.DateTime(), nullable=True),
            sa.Column("used_by_account_id", sa.Text(), sa.ForeignKey("accounts.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_invites_created_by_account_id", "invites", ["created_by_account_id"])

    if not _has_table("learners"):
        op.create_table(
            "learners",
            sa.Column("id", sa.Text(), primary_key=True),
            sa.Column("account_id", sa.Text(), sa.ForeignKey("accounts.id"), nullable=False),
            sa.Column("name", sa.Text(), nullable=False, server_default="Learner 1"),
            sa.Column("avatar_color", sa.Text(), nullable=False, server_default="sky"),
            sa.Column("active_year_band", sa.Text(), nullable=False, server_default="Y4"),
            sa.Column("exam_board_focus", sa.Text(), nullable=False, server_default="GL"),
            sa.Column("difficulty_cap", sa.Integer(), nullable=False, server_default="3"),
            sa.Column("daily_target", sa.Integer(), nullable=False, server_default="15"),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_learners_account_id", "learners", ["account_id"])

    if not _has_table("user_sessions"):
        op.create_table(
            "user_sessions",
            sa.Column("token_hash", sa.Text(), primary_key=True),
            sa.Column("account_id", sa.Text(), sa.ForeignKey("accounts.id"), nullable=False),
            sa.Column("active_learner_id", sa.Text(), sa.ForeignKey("learners.id"), nullable=True),
            sa.Column("kind", sa.Text(), nullable=False, server_default="app"),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_user_sessions_account_id", "user_sessions", ["account_id"])
        op.create_index("ix_user_sessions_kind", "user_sessions", ["kind"])
        op.create_index("ix_user_sessions_expires_at", "user_sessions", ["expires_at"])

    # Detect existing single-user data to preserve under the default bootstrap account + learner.
    has_legacy_data = False
    for tbl in ("learner_settings", "sessions", "attempts", "skill_mastery"):
        if _has_table(tbl):
            cnt = bind.execute(sa.text(f"SELECT COUNT(*) FROM {tbl}")).scalar() or 0
            if cnt > 0:
                has_legacy_data = True
                break

    if has_legacy_data:
        existing_acc = bind.execute(
            sa.text("SELECT id FROM accounts WHERE id = :id"), {"id": DEFAULT_ACCOUNT_ID}
        ).fetchone()
        if existing_acc is None:
            bind.execute(
                sa.text(
                    "INSERT INTO accounts (id, email, display_name, password_hash, parent_pin_hash, is_admin, created_at) "
                    "VALUES (:id, :email, :name, '', '', 1, :now)"
                ),
                {
                    "id": DEFAULT_ACCOUNT_ID,
                    "email": "admin@brightspark.local",
                    "name": "Family Account",
                    "now": now,
                },
            )
        existing_learner = bind.execute(
            sa.text("SELECT id FROM learners WHERE id = :id"), {"id": DEFAULT_LEARNER_ID}
        ).fetchone()
        if existing_learner is None:
            yb, eb, cap, target = "Y4", "GL", 3, 15
            if _has_table("learner_settings"):
                row = bind.execute(
                    sa.text(
                        "SELECT active_year_band, exam_board_focus, difficulty_cap, daily_target "
                        "FROM learner_settings WHERE id = 1"
                    )
                ).fetchone()
                if row is not None:
                    yb, eb, cap, target = row[0], row[1], row[2], row[3]
            bind.execute(
                sa.text(
                    "INSERT INTO learners (id, account_id, name, avatar_color, active_year_band, "
                    "exam_board_focus, difficulty_cap, daily_target, created_at, updated_at) "
                    "VALUES (:id, :acc, 'Learner 1', 'sky', :yb, :eb, :cap, :target, :now, :now)"
                ),
                {
                    "id": DEFAULT_LEARNER_ID,
                    "acc": DEFAULT_ACCOUNT_ID,
                    "yb": yb,
                    "eb": eb,
                    "cap": cap,
                    "target": target,
                    "now": now,
                },
            )

    # Scope sessions to learners
    if _has_table("sessions") and not _has_column("sessions", "learner_id"):
        with op.batch_alter_table("sessions") as batch:
            batch.add_column(sa.Column("learner_id", sa.Text(), nullable=True))
        bind.execute(
            sa.text("UPDATE sessions SET learner_id = :lid WHERE learner_id IS NULL"),
            {"lid": DEFAULT_LEARNER_ID},
        )
        with op.batch_alter_table("sessions") as batch:
            batch.alter_column("learner_id", existing_type=sa.Text(), nullable=False)
            batch.create_foreign_key("fk_sessions_learner_id", "learners", ["learner_id"], ["id"])
            batch.create_index("ix_sessions_learner_id", ["learner_id"])

    # Scope attempts to learners
    if _has_table("attempts") and not _has_column("attempts", "learner_id"):
        with op.batch_alter_table("attempts") as batch:
            batch.add_column(sa.Column("learner_id", sa.Text(), nullable=True))
        bind.execute(
            sa.text("UPDATE attempts SET learner_id = :lid WHERE learner_id IS NULL"),
            {"lid": DEFAULT_LEARNER_ID},
        )
        with op.batch_alter_table("attempts") as batch:
            batch.alter_column("learner_id", existing_type=sa.Text(), nullable=False)
            batch.create_foreign_key("fk_attempts_learner_id", "learners", ["learner_id"], ["id"])
            batch.create_index("ix_attempts_learner_id", ["learner_id"])

    # Rebuild skill_mastery with composite PK (learner_id, skill_id)
    if _has_table("skill_mastery") and not _has_column("skill_mastery", "learner_id"):
        op.create_table(
            "skill_mastery_new",
            sa.Column("learner_id", sa.Text(), sa.ForeignKey("learners.id"), primary_key=True),
            sa.Column("skill_id", sa.Text(), sa.ForeignKey("skills.id"), primary_key=True),
            sa.Column("mastery_score", sa.Float(), nullable=False, server_default="0.3"),
            sa.Column("streak", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("attempts_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("next_review_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )
        bind.execute(
            sa.text(
                "INSERT INTO skill_mastery_new (learner_id, skill_id, mastery_score, streak, "
                "attempts_count, next_review_at, updated_at) "
                "SELECT :lid, skill_id, mastery_score, streak, attempts_count, next_review_at, updated_at "
                "FROM skill_mastery"
            ),
            {"lid": DEFAULT_LEARNER_ID},
        )
        op.drop_table("skill_mastery")
        op.rename_table("skill_mastery_new", "skill_mastery")
        op.create_index("ix_skill_mastery_learner_id", "skill_mastery", ["learner_id"])
        op.create_index("ix_skill_mastery_skill_id", "skill_mastery", ["skill_id"])

    if _has_table("learner_settings"):
        op.drop_table("learner_settings")


def downgrade() -> None:
    # Destructive downgrade omitted intentionally for multi-tenant tables; restore from backup instead.
    pass
