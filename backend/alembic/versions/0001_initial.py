"""Initial BrightSpark 11+ schema (Y4-Y6 ready)

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-20
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "learner_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("active_year_band", sa.Text(), nullable=False, server_default="Y4"),
        sa.Column("exam_board_focus", sa.Text(), nullable=False, server_default="GL"),
        sa.Column("difficulty_cap", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("daily_target", sa.Integer(), nullable=False, server_default="15"),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "skills",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("subject", sa.Text(), nullable=False),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("year_band", sa.Text(), nullable=False, server_default="Y4"),
        sa.Column("exam_boards", sa.Text(), nullable=False, server_default='["GL", "ISEB"]'),
        sa.Column("generator_key", sa.Text(), nullable=False),
        sa.Column("generator_params_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("interaction", sa.Text(), nullable=False, server_default="mcq"),
        sa.Column("rule_summary", sa.Text(), nullable=False),
    )
    op.create_index("ix_skills_subject", "skills", ["subject"])
    op.create_index("ix_skills_year_band", "skills", ["year_band"])

    op.create_table(
        "sessions",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("mode", sa.Text(), nullable=False, server_default="learn"),
        sa.Column("year_band", sa.Text(), nullable=False, server_default="Y4"),
        sa.Column("exam_board", sa.Text(), nullable=False, server_default="GL"),
        sa.Column("subject_filter", sa.Text(), nullable=False, server_default="all"),
        sa.Column("target_count", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("timer_seconds", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("ended_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "pending_questions",
        sa.Column("question_id", sa.Text(), primary_key=True),
        sa.Column("session_id", sa.Text(), sa.ForeignKey("sessions.id"), nullable=False),
        sa.Column("skill_id", sa.Text(), sa.ForeignKey("skills.id"), nullable=False),
        sa.Column("question_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("graded_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_pending_questions_session_id", "pending_questions", ["session_id"])
    op.create_index("ix_pending_questions_skill_id", "pending_questions", ["skill_id"])

    op.create_table(
        "attempts",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("session_id", sa.Text(), sa.ForeignKey("sessions.id"), nullable=False),
        sa.Column(
            "question_id",
            sa.Text(),
            sa.ForeignKey("pending_questions.question_id"),
            nullable=False,
        ),
        sa.Column("skill_id", sa.Text(), sa.ForeignKey("skills.id"), nullable=False),
        sa.Column("seed", sa.Integer(), nullable=True),
        sa.Column("difficulty", sa.Integer(), nullable=False),
        sa.Column("year_band", sa.Text(), nullable=False, server_default="Y4"),
        sa.Column("question_snapshot_json", sa.Text(), nullable=False),
        sa.Column("learner_response", sa.Text(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("is_retry", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("distractor_tag", sa.Text(), nullable=True),
        sa.Column("hints_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("time_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_attempts_session_id", "attempts", ["session_id"])
    op.create_index("ix_attempts_question_id", "attempts", ["question_id"])
    op.create_index("ix_attempts_skill_id", "attempts", ["skill_id"])
    op.create_index("ix_attempts_distractor_tag", "attempts", ["distractor_tag"])

    op.create_table(
        "skill_mastery",
        sa.Column("skill_id", sa.Text(), sa.ForeignKey("skills.id"), primary_key=True),
        sa.Column("mastery_score", sa.Float(), nullable=False, server_default="0.3"),
        sa.Column("streak", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("attempts_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("next_review_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("session_id", sa.Text(), sa.ForeignKey("sessions.id"), nullable=False),
        sa.Column("question_id", sa.Text(), nullable=True),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_chat_messages_session_id", "chat_messages", ["session_id"])
    op.create_index("ix_chat_messages_question_id", "chat_messages", ["question_id"])


def downgrade() -> None:
    op.drop_table("chat_messages")
    op.drop_table("skill_mastery")
    op.drop_table("attempts")
    op.drop_table("pending_questions")
    op.drop_table("sessions")
    op.drop_table("skills")
    op.drop_table("learner_settings")

