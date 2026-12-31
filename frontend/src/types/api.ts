export type YearBand = "Y4" | "Y5" | "Y6";
export type Subject = "maths" | "english" | "vr" | "nvr";
export type SubjectFilter = "all" | Subject;
export type SessionMode = "learn" | "practice" | "sprint" | "mock";
export type ExamBoard = "GL" | "ISEB" | "mixed";
export type InteractionType = "mcq" | "short_input" | "numeric";
export type AvatarColor = "sky" | "emerald" | "amber" | "violet" | "rose";

export interface TextBlock {
  type: "text";
  content: string;
}

export interface PassageBlock {
  type: "passage";
  title: string;
  paragraphs: string[];
  numbered_lines: boolean;
  highlight_lines: number[];
}

export interface SvgBlock {
  type: "svg";
  view_box: string;
  markup: string;
  alt_text: string;
}

export interface MatrixCell {
  row: number;
  col: number;
  content: TextBlock | SvgBlock | null;
}

export interface MatrixBlock {
  type: "matrix";
  rows: number;
  cols: number;
  cells: MatrixCell[];
}

export type ContentBlock = TextBlock | PassageBlock | SvgBlock | MatrixBlock;

export interface Option {
  id: string;
  content: TextBlock | SvgBlock;
  distractor_tag?: string | null;
}

export interface Question {
  id: string;
  skill_id: string;
  skill_title?: string;
  subject: Subject;
  year_band: YearBand;
  difficulty: number;
  seed?: number | null;
  interaction: InteractionType;
  prompt: ContentBlock[];
  options: Option[];
  answer?: string;
  hints_given?: number;
  elapsed_ms?: number;
  unit_label?: string | null;
  hints: string[];
  explanation?: string;
  rule_summary: string;
  metadata?: Record<string, unknown>;
}

export interface HealthResponse {
  status: string;
  db_ok: boolean;
  llm_configured: boolean;
  skills_count: number;
}

export interface AccountDTO {
  id: string;
  email: string;
  display_name: string;
  is_admin: boolean;
}

export interface LearnerDTO {
  id: string;
  name: string;
  avatar_color: AvatarColor;
  active_year_band: YearBand;
  exam_board_focus: ExamBoard;
  difficulty_cap: number;
  daily_target: number;
}

export interface InviteDTO {
  code: string;
  note: string;
  max_uses: number;
  uses_count: number;
  expires_at: string | null;
  created_at: string;
  is_active: boolean;
}

export interface AuthStatusResponse {
  authenticated: boolean;
  username_required: boolean;
  account?: AccountDTO | null;
  active_learner_id?: string | null;
  learners?: LearnerDTO[];
}

export interface LoginResponse {
  authenticated: boolean;
  expires_in: number;
  account?: AccountDTO | null;
  active_learner_id?: string | null;
  learners?: LearnerDTO[];
}

export interface SkillWithMastery {
  id: string;
  subject: Subject;
  category: string;
  title: string;
  year_band: YearBand;
  exam_boards: string[];
  interaction: string;
  rule_summary: string;
  mastery_score: number;
  streak: number;
  attempts_count: number;
  next_review_at: string;
}

export interface LearnerSettingsDTO {
  active_year_band: YearBand;
  exam_board_focus: ExamBoard;
  difficulty_cap: number;
  daily_target: number;
  available_year_bands: YearBand[];
}

export interface AttemptSummary {
  id: string;
  question_id: string;
  skill_id: string;
  skill_title: string;
  subject: Subject;
  difficulty: number;
  learner_response: string;
  correct_answer?: string | null;
  is_correct: boolean;
  is_retry: boolean;
  distractor_tag?: string | null;
  distractor_label?: string | null;
  hints_used: number;
  time_ms: number;
  created_at: string;
  question_snapshot?: Question | null;
}

export interface SessionResponse {
  id: string;
  mode: SessionMode;
  year_band: YearBand;
  exam_board: ExamBoard;
  subject_filter: SubjectFilter;
  skill_filter?: string | null;
  preset?: "standard" | "mtc";
  target_count: number;
  timer_seconds: number | null;
  started_at: string;
  ended_at: string | null;
  completed_count: number;
  correct_count: number;
  avg_time_ms: number;
  remaining_seconds: number | null;
  attempts: AttemptSummary[];
}

export interface UpdatedMasteryDTO {
  skill_id: string;
  mastery_score: number;
  streak: number;
  attempts_count: number;
  next_review_at: string;
}

export interface GradeResponse {
  attempt_id: string;
  is_correct: boolean;
  is_retry: boolean;
  attempt_number: number;
  max_attempts: number;
  eliminated_options?: string[];
  correct_answer?: string | null;
  explanation?: string | null;
  distractor_tag?: string | null;
  distractor_label?: string | null;
  can_retry: boolean;
  updated_mastery: UpdatedMasteryDTO;
}

export interface ChatRequest {
  session_id: string;
  question_id?: string | null;
  action: "hint" | "explain_mistake" | "freeform" | "generate_english";
  hint_level?: number;
  message?: string;
}

export interface ParentVerifyResponse {
  verified: boolean;
  token: string;
  expires_in: number;
}

export interface RecurringMistakeDTO {
  distractor_tag: string;
  label: string;
  count: number;
  subject?: string | null;
}

export interface SubjectPacingDTO {
  subject: Subject;
  avg_time_ms: number;
  attempts_count: number;
  accuracy_pct: number;
}

export interface ParentOverviewResponse {
  account: AccountDTO;
  active_learner: LearnerDTO;
  learners: LearnerDTO[];
  settings: LearnerSettingsDTO;
  skills: SkillWithMastery[];
  top_mistakes: RecurringMistakeDTO[];
  subject_pacing: SubjectPacingDTO[];
  recent_sessions: SessionResponse[];
  recent_attempts: AttemptSummary[];
}

export interface AttemptReplayResponse {
  id: string;
  session_id: string;
  skill_id: string;
  skill_title: string;
  subject: Subject;
  difficulty: number;
  year_band: YearBand;
  learner_response: string;
  is_correct: boolean;
  is_retry: boolean;
  distractor_tag: string | null;
  distractor_label: string | null;
  hints_used: number;
  time_ms: number;
  created_at: string;
  question: Question;
}

