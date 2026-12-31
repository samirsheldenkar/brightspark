from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.question import SessionMode, Subject, YearBand

SubjectFilter = Literal["all", "maths", "english", "vr", "nvr"]
MAX_RESPONSE_CHARS = 200
MAX_CHAT_MESSAGE_CHARS = 500
MAX_ID_CHARS = 64
MAX_TIME_MS = 60 * 60 * 1000
ExamBoard = Literal["GL", "ISEB", "mixed"]
SessionPreset = Literal["standard", "mtc"]
AvatarColor = Literal["sky", "emerald", "amber", "violet", "rose"]


class HealthResponse(BaseModel):
    status: str
    db_ok: bool
    llm_configured: bool
    skills_count: int


class AccountDTO(BaseModel):
    id: str
    email: str
    display_name: str
    is_admin: bool


class LearnerDTO(BaseModel):
    id: str
    name: str
    avatar_color: AvatarColor
    active_year_band: YearBand
    exam_board_focus: ExamBoard
    difficulty_cap: int
    daily_target: int


class AuthStatusResponse(BaseModel):
    authenticated: bool
    username_required: bool = False
    account: AccountDTO | None = None
    active_learner_id: str | None = None
    learners: list[LearnerDTO] = Field(default_factory=list)


class LoginRequest(BaseModel):
    email: str = Field(default="", max_length=160)
    username: str = Field(default="", max_length=160)
    password: str = Field(min_length=1, max_length=128)


class LoginResponse(BaseModel):
    authenticated: bool
    expires_in: int
    account: AccountDTO | None = None
    active_learner_id: str | None = None
    learners: list[LearnerDTO] = Field(default_factory=list)


class RegisterRequest(BaseModel):
    invite_code: str = Field(min_length=4, max_length=64)
    email: str = Field(min_length=5, max_length=160)
    display_name: str = Field(default="Family Account", min_length=1, max_length=80)
    password: str = Field(min_length=6, max_length=128)
    parent_pin: str = Field(min_length=4, max_length=64)
    learner_name: str = Field(default="Learner 1", min_length=1, max_length=60)
    avatar_color: AvatarColor = "sky"


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=6, max_length=128)


class ChangePinRequest(BaseModel):
    current_pin: str = Field(min_length=1, max_length=64)
    new_pin: str = Field(min_length=4, max_length=64)


class SelectLearnerRequest(BaseModel):
    learner_id: str = Field(min_length=1, max_length=MAX_ID_CHARS)


class CreateLearnerRequest(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    avatar_color: AvatarColor = "sky"
    active_year_band: YearBand = "Y4"
    exam_board_focus: ExamBoard = "GL"
    difficulty_cap: int = Field(default=3, ge=1, le=3)
    daily_target: int = Field(default=15, ge=5, le=100)


class UpdateLearnerRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    avatar_color: AvatarColor | None = None
    active_year_band: YearBand | None = None
    exam_board_focus: ExamBoard | None = None
    difficulty_cap: int | None = Field(default=None, ge=1, le=3)
    daily_target: int | None = Field(default=None, ge=5, le=100)


class CreateInviteRequest(BaseModel):
    note: str = Field(default="", max_length=120)
    max_uses: int = Field(default=1, ge=1, le=25)
    expires_days: int | None = Field(default=14, ge=1, le=365)


class InviteDTO(BaseModel):
    code: str
    note: str
    max_uses: int
    uses_count: int
    expires_at: datetime | None
    created_at: datetime
    is_active: bool


class SkillWithMastery(BaseModel):
    id: str
    subject: Subject
    category: str
    title: str
    year_band: YearBand
    exam_boards: list[str]
    interaction: str
    rule_summary: str
    mastery_score: float
    streak: int
    attempts_count: int
    next_review_at: datetime


class LearnerSettingsDTO(BaseModel):
    active_year_band: YearBand
    exam_board_focus: ExamBoard
    difficulty_cap: int = Field(ge=1, le=3)
    daily_target: int = Field(ge=5, le=100)
    available_year_bands: list[YearBand] = Field(default_factory=lambda: ["Y4"])


class UpdateSettingsRequest(BaseModel):
    learner_id: str | None = Field(default=None, max_length=MAX_ID_CHARS)
    active_year_band: YearBand | None = None
    exam_board_focus: ExamBoard | None = None
    difficulty_cap: int | None = Field(default=None, ge=1, le=3)
    daily_target: int | None = Field(default=None, ge=5, le=100)


class CreateSessionRequest(BaseModel):
    mode: SessionMode = "learn"
    year_band: YearBand = "Y4"
    subject_filter: SubjectFilter = "all"
    skill_filter: str | None = Field(default=None, max_length=MAX_ID_CHARS)
    preset: SessionPreset = "standard"
    target_count: int = Field(default=10, ge=1, le=50)
    exam_board: ExamBoard = "GL"


class AttemptSummary(BaseModel):
    id: str
    question_id: str
    skill_id: str
    skill_title: str
    subject: Subject
    difficulty: int
    learner_response: str
    correct_answer: str | None = None
    is_correct: bool
    is_retry: bool
    distractor_tag: str | None = None
    distractor_label: str | None = None
    hints_used: int
    time_ms: int
    created_at: datetime
    question_snapshot: dict[str, Any] | None = None


class SessionResponse(BaseModel):
    id: str
    mode: SessionMode
    year_band: YearBand
    exam_board: ExamBoard
    subject_filter: SubjectFilter
    skill_filter: str | None = None
    preset: SessionPreset = "standard"
    target_count: int
    timer_seconds: int | None
    started_at: datetime
    ended_at: datetime | None
    completed_count: int = 0
    correct_count: int = 0
    avg_time_ms: int = 0
    remaining_seconds: int | None = None
    attempts: list[AttemptSummary] = Field(default_factory=list)


class GradeRequest(BaseModel):
    question_id: str = Field(max_length=MAX_ID_CHARS)
    response: str = Field(max_length=MAX_RESPONSE_CHARS)
    hints_used: int = Field(default=0, ge=0, le=10)
    time_ms: int = Field(default=0, ge=0)

    @field_validator("time_ms")
    @classmethod
    def _cap_time(cls, v: int) -> int:
        # Tabs left open for hours should not skew pacing stats or overflow SQLite integers.
        return min(v, MAX_TIME_MS)


class UpdatedMasteryDTO(BaseModel):
    skill_id: str
    mastery_score: float
    streak: int
    attempts_count: int
    next_review_at: datetime


class GradeResponse(BaseModel):
    attempt_id: str
    is_correct: bool
    is_retry: bool
    attempt_number: int = 1
    max_attempts: int = 1
    eliminated_options: list[str] = Field(default_factory=list)
    correct_answer: str | None = None
    explanation: str | None = None
    distractor_tag: str | None = None
    distractor_label: str | None = None
    can_retry: bool = False
    updated_mastery: UpdatedMasteryDTO


class ChatRequest(BaseModel):
    session_id: str = Field(max_length=MAX_ID_CHARS)
    question_id: str | None = Field(default=None, max_length=MAX_ID_CHARS)
    action: Literal["hint", "explain_mistake", "freeform", "generate_english"] = "hint"
    hint_level: int = Field(default=1, ge=1, le=3)
    message: str | None = Field(default=None, max_length=MAX_CHAT_MESSAGE_CHARS)


class RecurringMistakeDTO(BaseModel):
    distractor_tag: str
    label: str
    count: int
    subject: str | None = None


class SubjectPacingDTO(BaseModel):
    subject: Subject
    avg_time_ms: int
    attempts_count: int
    accuracy_pct: float


class ParentOverviewResponse(BaseModel):
    account: AccountDTO
    active_learner: LearnerDTO
    learners: list[LearnerDTO] = Field(default_factory=list)
    settings: LearnerSettingsDTO
    skills: list[SkillWithMastery]
    top_mistakes: list[RecurringMistakeDTO]
    subject_pacing: list[SubjectPacingDTO]
    recent_sessions: list[SessionResponse]
    recent_attempts: list[AttemptSummary]


class AttemptReplayResponse(BaseModel):
    id: str
    session_id: str
    skill_id: str
    skill_title: str
    subject: Subject
    difficulty: int
    year_band: YearBand
    learner_response: str
    is_correct: bool
    is_retry: bool
    distractor_tag: str | None
    distractor_label: str | None
    hints_used: int
    time_ms: int
    created_at: datetime
    question: dict[str, Any]


class ParentVerifyResponse(BaseModel):
    verified: bool
    token: str
    expires_in: int


class ResetMasteryRequest(BaseModel):
    learner_id: str | None = Field(default=None, max_length=MAX_ID_CHARS)
    scope: Literal["skill", "all"] = "all"
    skill_id: str | None = Field(default=None, max_length=MAX_ID_CHARS)

