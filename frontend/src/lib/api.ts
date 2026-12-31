import type {
  AttemptReplayResponse,
  AuthStatusResponse,
  AvatarColor,
  ExamBoard,
  GradeResponse,
  HealthResponse,
  InviteDTO,
  LearnerDTO,
  LearnerSettingsDTO,
  LoginResponse,
  ParentOverviewResponse,
  ParentVerifyResponse,
  Question,
  SessionMode,
  SessionResponse,
  SkillWithMastery,
  SubjectFilter,
  YearBand,
} from "../types/api";

export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export async function errorFromResponse(res: Response): Promise<ApiError> {
  let detail = `Request failed (${res.status})`;
  try {
    const body = await res.json();
    if (typeof body?.detail === "string") detail = body.detail;
  } catch {
    // ignore JSON parse failure
  }
  return new ApiError(detail, res.status);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.body !== undefined && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const res = await fetch(path, { credentials: "same-origin", ...init, headers });
  if (!res.ok) {
    const err = await errorFromResponse(res);
    if (err.status === 401 && err.message === "Authentication required.") {
      window.dispatchEvent(new CustomEvent("brightspark:unauthenticated"));
    }
    throw err;
  }
  return (await res.json()) as T;
}

const bearer = (token: string) => ({ Authorization: `Bearer ${token}` });

export const api = {
  health: () => request<HealthResponse>("/api/health"),
  authStatus: () => request<AuthStatusResponse>("/api/auth/status"),
  appLogin: (payload: { email?: string; username?: string; password: string }) =>
    request<LoginResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: payload.email ?? "",
        username: payload.username ?? "",
        password: payload.password,
      }),
    }),
  appRegister: (payload: {
    invite_code: string;
    email: string;
    display_name: string;
    password: string;
    parent_pin: string;
    learner_name: string;
    avatar_color: AvatarColor;
  }) =>
    request<LoginResponse>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  appLogout: () =>
    request<{ logged_out: boolean }>("/api/auth/logout", {
      method: "POST",
    }),
  listLearners: () => request<LearnerDTO[]>("/api/learners"),
  selectLearner: (learnerId: string) =>
    request<LearnerDTO>("/api/learners/select", {
      method: "POST",
      body: JSON.stringify({ learner_id: learnerId }),
    }),
  getSettings: () => request<LearnerSettingsDTO>("/api/settings"),
  getSkills: (yearBand?: YearBand) =>
    request<SkillWithMastery[]>(yearBand ? `/api/skills?year_band=${yearBand}` : "/api/skills"),

  createSession: (payload: {
    mode: SessionMode;
    year_band: YearBand;
    subject_filter: SubjectFilter;
    skill_filter?: string | null;
    preset?: "standard" | "mtc";
    target_count: number;
    exam_board?: ExamBoard;
  }) =>
    request<SessionResponse>("/api/sessions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getSession: (sessionId: string) =>
    request<SessionResponse>(`/api/sessions/${encodeURIComponent(sessionId)}`),

  nextQuestion: (sessionId: string) =>
    request<Question>(`/api/sessions/${encodeURIComponent(sessionId)}/next`),

  gradeAttempt: (
    sessionId: string,
    payload: { question_id: string; response: string; hints_used: number; time_ms: number }
  ) =>
    request<GradeResponse>(`/api/sessions/${encodeURIComponent(sessionId)}/grade`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  endSession: (sessionId: string) =>
    request<SessionResponse>(`/api/sessions/${encodeURIComponent(sessionId)}/end`, {
      method: "POST",
    }),

  verifyPin: (pin: string) =>
    request<ParentVerifyResponse>("/api/parent/verify", {
      method: "POST",
      headers: { "X-Parent-Pin": pin },
    }),

  logout: (token: string) =>
    request<{ logged_out: boolean }>("/api/parent/logout", {
      method: "POST",
      headers: bearer(token),
    }),

  parentOverview: (token: string, learnerId?: string) =>
    request<ParentOverviewResponse>(
      learnerId
        ? `/api/parent/overview?learner_id=${encodeURIComponent(learnerId)}`
        : "/api/parent/overview",
      { headers: bearer(token) }
    ),

  replayAttempt: (token: string, attemptId: string) =>
    request<AttemptReplayResponse>(`/api/parent/attempts/${encodeURIComponent(attemptId)}`, {
      headers: bearer(token),
    }),

  updateSettings: (
    token: string,
    payload: Partial<{
      learner_id: string;
      active_year_band: YearBand;
      exam_board_focus: ExamBoard;
      difficulty_cap: number;
      daily_target: number;
    }>
  ) =>
    request<LearnerSettingsDTO>("/api/parent/settings", {
      method: "PATCH",
      headers: bearer(token),
      body: JSON.stringify(payload),
    }),

  resetMastery: (token: string, scope: "all" | "skill", skillId?: string, learnerId?: string) =>
    request<{ reset: string }>("/api/parent/reset", {
      method: "POST",
      headers: bearer(token),
      body: JSON.stringify({ scope, skill_id: skillId, learner_id: learnerId }),
    }),

  createLearner: (
    token: string,
    payload: {
      name: string;
      avatar_color?: AvatarColor;
      active_year_band?: YearBand;
      exam_board_focus?: ExamBoard;
      difficulty_cap?: number;
      daily_target?: number;
    }
  ) =>
    request<LearnerDTO>("/api/parent/learners", {
      method: "POST",
      headers: bearer(token),
      body: JSON.stringify(payload),
    }),

  updateLearner: (
    token: string,
    learnerId: string,
    payload: Partial<{
      name: string;
      avatar_color: AvatarColor;
      active_year_band: YearBand;
      exam_board_focus: ExamBoard;
      difficulty_cap: number;
      daily_target: number;
    }>
  ) =>
    request<LearnerDTO>(`/api/parent/learners/${encodeURIComponent(learnerId)}`, {
      method: "PATCH",
      headers: bearer(token),
      body: JSON.stringify(payload),
    }),

  deleteLearner: (token: string, learnerId: string) =>
    request<{ deleted: string; fallback_learner_id: string }>(
      `/api/parent/learners/${encodeURIComponent(learnerId)}`,
      {
        method: "DELETE",
        headers: bearer(token),
      }
    ),

  changePassword: (token: string, currentPassword: string, newPassword: string) =>
    request<{ changed: string }>("/api/parent/account/password", {
      method: "POST",
      headers: bearer(token),
      body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
    }),

  changePin: (token: string, currentPin: string, newPin: string) =>
    request<{ changed: string }>("/api/parent/account/pin", {
      method: "POST",
      headers: bearer(token),
      body: JSON.stringify({ current_pin: currentPin, new_pin: newPin }),
    }),

  listInvites: (token: string) =>
    request<InviteDTO[]>("/api/parent/invites", {
      headers: bearer(token),
    }),

  createInvite: (
    token: string,
    payload: { note?: string; max_uses?: number; expires_days?: number | null }
  ) =>
    request<InviteDTO>("/api/parent/invites", {
      method: "POST",
      headers: bearer(token),
      body: JSON.stringify(payload),
    }),

  deleteInvite: (token: string, code: string) =>
    request<{ revoked: string }>(`/api/parent/invites/${encodeURIComponent(code)}`, {
      method: "DELETE",
      headers: bearer(token),
    }),
};
