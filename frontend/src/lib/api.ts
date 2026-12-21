import type {
  AttemptReplayResponse,
  AuthStatusResponse,
  ExamBoard,
  GradeResponse,
  HealthResponse,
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
  appLogin: (payload: { username?: string; password: string }) =>
    request<LoginResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username: payload.username ?? "", password: payload.password }),
    }),
  appLogout: () =>
    request<{ logged_out: boolean }>("/api/auth/logout", {
      method: "POST",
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

  parentOverview: (token: string) =>
    request<ParentOverviewResponse>("/api/parent/overview", { headers: bearer(token) }),

  replayAttempt: (token: string, attemptId: string) =>
    request<AttemptReplayResponse>(`/api/parent/attempts/${encodeURIComponent(attemptId)}`, {
      headers: bearer(token),
    }),

  updateSettings: (
    token: string,
    payload: Partial<{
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

  resetMastery: (token: string, scope: "all" | "skill", skillId?: string) =>
    request<{ reset: string }>("/api/parent/reset", {
      method: "POST",
      headers: bearer(token),
      body: JSON.stringify({ scope, skill_id: skillId }),
    }),
};
