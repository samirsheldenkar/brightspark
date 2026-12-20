import type {
  AttemptReplayResponse,
  ExamBoard,
  GradeResponse,
  HealthResponse,
  LearnerSettingsDTO,
  ParentOverviewResponse,
  Question,
  SessionMode,
  SessionResponse,
  SkillWithMastery,
  SubjectFilter,
  YearBand,
} from "../types/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // ignore JSON parse failure
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => request<HealthResponse>("/api/health"),
  getSettings: () => request<LearnerSettingsDTO>("/api/settings"),
  getSkills: (yearBand?: YearBand) =>
    request<SkillWithMastery[]>(yearBand ? `/api/skills?year_band=${yearBand}` : "/api/skills"),

  createSession: (payload: {
    mode: SessionMode;
    year_band: YearBand;
    subject_filter: SubjectFilter;
    target_count: number;
    exam_board?: ExamBoard;
  }) =>
    request<SessionResponse>("/api/sessions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getSession: (sessionId: string) => request<SessionResponse>(`/api/sessions/${sessionId}`),

  nextQuestion: (sessionId: string) => request<Question>(`/api/sessions/${sessionId}/next`),

  gradeAttempt: (
    sessionId: string,
    payload: { question_id: string; response: string; hints_used: number; time_ms: number }
  ) =>
    request<GradeResponse>(`/api/sessions/${sessionId}/grade`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  endSession: (sessionId: string) =>
    request<SessionResponse>(`/api/sessions/${sessionId}/end`, { method: "POST" }),

  verifyPin: (pin: string) =>
    request<{ verified: boolean }>("/api/parent/verify", {
      method: "POST",
      headers: { "X-Parent-Pin": pin },
    }),

  parentOverview: (pin: string) =>
    request<ParentOverviewResponse>("/api/parent/overview", {
      headers: { "X-Parent-Pin": pin },
    }),

  replayAttempt: (pin: string, attemptId: string) =>
    request<AttemptReplayResponse>(`/api/parent/attempts/${attemptId}`, {
      headers: { "X-Parent-Pin": pin },
    }),

  updateSettings: (
    pin: string,
    payload: Partial<{
      active_year_band: YearBand;
      exam_board_focus: ExamBoard;
      difficulty_cap: number;
      daily_target: number;
    }>
  ) =>
    request<LearnerSettingsDTO>("/api/parent/settings", {
      method: "PATCH",
      headers: { "X-Parent-Pin": pin },
      body: JSON.stringify(payload),
    }),

  resetMastery: (pin: string, scope: "all" | "skill", skillId?: string) =>
    request<{ reset: string }>("/api/parent/reset", {
      method: "POST",
      headers: { "X-Parent-Pin": pin },
      body: JSON.stringify({ scope, skill_id: skillId }),
    }),
};

