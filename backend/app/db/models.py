from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(UTC)


class Account(SQLModel, table=True):
    __tablename__ = "accounts"

    id: str = Field(primary_key=True)
    email: str = Field(index=True, unique=True)
    display_name: str = Field(default="Family Account")
    password_hash: str = Field(default="")
    parent_pin_hash: str = Field(default="")
    is_admin: bool = Field(default=False)
    created_at: datetime = Field(default_factory=utc_now)


class Invite(SQLModel, table=True):
    __tablename__ = "invites"

    code: str = Field(primary_key=True)
    created_by_account_id: str = Field(foreign_key="accounts.id", index=True)
    note: str = Field(default="")
    max_uses: int = Field(default=1)
    uses_count: int = Field(default=0)
    expires_at: datetime | None = Field(default=None)
    used_by_account_id: str | None = Field(default=None, foreign_key="accounts.id")
    created_at: datetime = Field(default_factory=utc_now)


class Learner(SQLModel, table=True):
    __tablename__ = "learners"

    id: str = Field(primary_key=True)
    account_id: str = Field(foreign_key="accounts.id", index=True)
    name: str = Field(default="Learner 1")
    avatar_color: str = Field(default="sky")
    active_year_band: str = Field(default="Y4")
    exam_board_focus: str = Field(default="GL")
    difficulty_cap: int = Field(default=3)
    daily_target: int = Field(default=15)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class UserSession(SQLModel, table=True):
    __tablename__ = "user_sessions"

    token_hash: str = Field(primary_key=True)
    account_id: str = Field(foreign_key="accounts.id", index=True)
    active_learner_id: str | None = Field(default=None, foreign_key="learners.id")
    kind: str = Field(default="app", index=True)  # "app" | "parent"
    app_session_hash: str | None = Field(default=None, index=True)
    expires_at: datetime = Field(index=True)
    created_at: datetime = Field(default_factory=utc_now)


class Skill(SQLModel, table=True):
    __tablename__ = "skills"

    id: str = Field(primary_key=True)
    subject: str = Field(index=True)
    category: str
    title: str
    year_band: str = Field(default="Y4", index=True)
    exam_boards: str = Field(default='["GL", "ISEB"]')
    generator_key: str
    generator_params_json: str = Field(default="{}")
    interaction: str = Field(default="mcq")
    rule_summary: str


class PracticeSession(SQLModel, table=True):
    __tablename__ = "sessions"

    id: str = Field(primary_key=True)
    learner_id: str = Field(foreign_key="learners.id", index=True)
    mode: str = Field(default="learn")
    year_band: str = Field(default="Y4")
    exam_board: str = Field(default="GL")
    subject_filter: str = Field(default="all")
    skill_filter: str | None = Field(default=None)
    preset: str = Field(default="standard")
    target_count: int = Field(default=10)
    timer_seconds: int | None = Field(default=None)
    started_at: datetime = Field(default_factory=utc_now)
    ended_at: datetime | None = Field(default=None)


class PendingQuestion(SQLModel, table=True):
    __tablename__ = "pending_questions"

    question_id: str = Field(primary_key=True)
    session_id: str = Field(foreign_key="sessions.id", index=True)
    skill_id: str = Field(foreign_key="skills.id", index=True)
    question_json: str
    created_at: datetime = Field(default_factory=utc_now)
    graded_at: datetime | None = Field(default=None)
    hints_given: int = Field(default=0)


class Attempt(SQLModel, table=True):
    __tablename__ = "attempts"

    id: str = Field(primary_key=True)
    learner_id: str = Field(foreign_key="learners.id", index=True)
    session_id: str = Field(foreign_key="sessions.id", index=True)
    question_id: str = Field(foreign_key="pending_questions.question_id", index=True)
    skill_id: str = Field(foreign_key="skills.id", index=True)
    seed: int | None = Field(default=None)
    difficulty: int
    year_band: str = Field(default="Y4")
    question_snapshot_json: str
    learner_response: str
    is_correct: bool
    is_retry: bool = Field(default=False)
    distractor_tag: str | None = Field(default=None, index=True)
    hints_used: int = Field(default=0)
    time_ms: int = Field(default=0)
    created_at: datetime = Field(default_factory=utc_now)


class SkillMastery(SQLModel, table=True):
    __tablename__ = "skill_mastery"

    learner_id: str = Field(primary_key=True, foreign_key="learners.id", index=True)
    skill_id: str = Field(primary_key=True, foreign_key="skills.id", index=True)
    mastery_score: float = Field(default=0.30)
    streak: int = Field(default=0)
    attempts_count: int = Field(default=0)
    next_review_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class ChatMessage(SQLModel, table=True):
    __tablename__ = "chat_messages"

    id: str = Field(primary_key=True)
    session_id: str = Field(foreign_key="sessions.id", index=True)
    question_id: str | None = Field(default=None, index=True)
    role: str
    content: str
    created_at: datetime = Field(default_factory=utc_now)
