import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  CheckCircle2,
  Clock,
  RotateCcw,
  Sparkles,
  Trophy,
  XCircle,
} from "lucide-react";
import { QuestionStage } from "../components/QuestionStage";
import { TutorDrawer, type TutorMessage } from "../components/TutorDrawer";
import { BlockRenderer } from "../components/blocks/BlockRenderer";
import { SvgBlockView } from "../components/blocks/SvgBlockView";
import { ApiError, api } from "../lib/api";
import { streamTutorChat } from "../lib/sse";
import type { AttemptSummary, GradeResponse, Question, SessionResponse } from "../types/api";

const MTC_ITEM_SECONDS = 6;
const MTC_PAUSE_SECONDS = 3;

function isTypingInEditable(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  if (target.isContentEditable) return true;
  if (
    target instanceof HTMLInputElement ||
    target instanceof HTMLTextAreaElement ||
    target instanceof HTMLSelectElement
  ) {
    return !target.disabled;
  }
  return false;
}

function isEnabledInteractiveControl(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  const ctrl = target.closest("button, a, [role='button'], [role='radio']");
  if (!ctrl) return false;
  if (ctrl instanceof HTMLButtonElement && ctrl.disabled) return false;
  return true;
}

function formatClock(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export function Practice() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const [session, setSession] = useState<SessionResponse | null>(null);
  const [question, setQuestion] = useState<Question | null>(null);
  const [selectedValue, setSelectedValue] = useState("");
  const [gradeResult, setGradeResult] = useState<GradeResponse | null>(null);
  const [eliminatedOptions, setEliminatedOptions] = useState<string[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Per-question tracking
  const [answeredCount, setAnsweredCount] = useState(0);
  const [hintCount, setHintCount] = useState(0);
  const questionStartRef = useRef<number>(Date.now());

  // Sprint timer (the server enforces the deadline; this is only the on-screen countdown)
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);

  // Tutor drawer & SSE
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [messages, setMessages] = useState<TutorMessage[]>([]);
  const [streaming, setStreaming] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  // Mistake review mode on summary screen
  const [reviewingMistakes, setReviewingMistakes] = useState(false);
  const [mistakeIndex, setMistakeIndex] = useState(0);

  const abortStream = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setStreaming(false);
  }, []);

  const loadNextQuestion = useCallback(
    async (sid: string) => {
      abortStream();
      setSelectedValue("");
      setGradeResult(null);
      setEliminatedOptions([]);
      setHintCount(0);
      setMessages([]);
      setDrawerOpen(false);
      const q = await api.nextQuestion(sid);
      setQuestion(q);
      // A re-served question keeps the hints already given and elapsed time across a page refresh.
      setHintCount(q.hints_given ?? 0);
      questionStartRef.current = Date.now() - (q.elapsed_ms ?? 0);
    },
    [abortStream]
  );

  const finishSession = useCallback(
    async (sid: string) => {
      abortStream();
      setGradeResult(null);
      setEliminatedOptions([]);
      const summary = await api.endSession(sid);
      setSession(summary);
      setQuestion(null);
    },
    [abortStream]
  );

  useEffect(() => {
    document.title = "Practice Session | BrightSpark 11+";
    if (!sessionId) return;
    let active = true;
    (async () => {
      try {
        setLoading(true);
        const s = await api.getSession(sessionId);
        if (!active) return;
        setSession(s);
        setAnsweredCount(s.completed_count);
        if (s.remaining_seconds !== null) {
          setSecondsLeft(s.remaining_seconds);
        }
        if (s.ended_at === null) {
          if (s.completed_count >= s.target_count) {
            await finishSession(sessionId);
          } else {
            await loadNextQuestion(sessionId);
          }
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load session");
      } finally {
        if (active) setLoading(false);
      }
    })();

    return () => {
      active = false;
      abortStream();
    };
  }, [sessionId, loadNextQuestion, finishSession, abortStream]);

  // Sprint countdown timer
  useEffect(() => {
    if (!session || session.mode !== "sprint" || session.ended_at !== null) return;
    if (secondsLeft === null) return;
    if (secondsLeft <= 0) {
      if (sessionId) void finishSession(sessionId);
      return;
    }
    const id = window.setInterval(() => {
      setSecondsLeft((prev) => (prev !== null && prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => window.clearInterval(id);
  }, [session, secondsLeft, sessionId, finishSession]);

  // MTC: each item has its own 6 second limit, then a 3 second pause before the next item.
  const isMtc = session?.preset === "mtc";
  const [itemSecondsLeft, setItemSecondsLeft] = useState<number | null>(null);
  const selectedValueRef = useRef(selectedValue);
  selectedValueRef.current = selectedValue;
  const submitRef = useRef<(val: string) => Promise<void>>(async () => undefined);
  const nextRef = useRef<() => Promise<void>>(async () => undefined);
  // loadNextQuestion clears gradeResult before the next question arrives, so the graded
  // question briefly looks unanswered; this stops the timer re-submitting it.
  const gradedQuestionIdRef = useRef<string | null>(null);

  useEffect(() => {
    if (
      !isMtc ||
      !question ||
      gradeResult ||
      submitting ||
      session?.ended_at ||
      gradedQuestionIdRef.current === question.id
    ) {
      setItemSecondsLeft(null);
      return;
    }
    let fired = false;
    const tick = () => {
      const left = MTC_ITEM_SECONDS - (Date.now() - questionStartRef.current) / 1000;
      if (left > 0) {
        setItemSecondsLeft(Math.ceil(left));
        return;
      }
      setItemSecondsLeft(0);
      if (!fired) {
        fired = true;
        void submitRef.current(selectedValueRef.current.trim());
      }
    };
    tick();
    const id = window.setInterval(tick, 200);
    return () => window.clearInterval(id);
  }, [isMtc, question, gradeResult, submitting, session?.ended_at]);

  useEffect(() => {
    if (!isMtc || !gradeResult || session?.ended_at) return;
    const id = window.setTimeout(() => void nextRef.current(), MTC_PAUSE_SECONDS * 1000);
    return () => window.clearTimeout(id);
  }, [isMtc, gradeResult, session?.ended_at]);

  const sendTutorAction = useCallback(
    async (
      action: "hint" | "explain_mistake" | "freeform",
      opts?: { hintLevel?: number; userMessage?: string; targetQuestionId?: string }
    ) => {
      if (!sessionId) return;
      const qId = opts?.targetQuestionId ?? question?.id ?? null;
      abortStream();

      const controller = new AbortController();
      abortRef.current = controller;
      setDrawerOpen(true);
      setStreaming(true);

      const userLabel =
        opts?.userMessage ??
        (action === "hint"
          ? `Hint ${opts?.hintLevel ?? 1}, please!`
          : "Can you explain my mistake?");

      const stamp = Date.now();
      const userMsgId = `usr-${stamp}`;
      const assistantMsgId = `asst-${stamp}`;
      setMessages((prev) => [
        ...prev,
        { id: userMsgId, role: "user", content: userLabel },
        { id: assistantMsgId, role: "assistant", content: "" },
      ]);

      try {
        await streamTutorChat(
          {
            session_id: sessionId,
            question_id: qId,
            action,
            hint_level: opts?.hintLevel ?? 1,
            message: opts?.userMessage,
          },
          {
            onQuestion: (newQ) => {
              setQuestion(newQ);
              setSelectedValue("");
              setGradeResult(null);
              setEliminatedOptions([]);
              setHintCount(newQ.hints_given ?? 0);
              questionStartRef.current = Date.now() - (newQ.elapsed_ms ?? 0);
            },
            onToken: (delta) => {
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantMsgId ? { ...m, content: m.content + delta } : m
                )
              );
            },
            onDone: (info) => {
              setMessages((prev) =>
                prev.map((m) => (m.id === assistantMsgId ? { ...m, source: info.source } : m))
              );
            },
          },
          controller.signal
        );
      } catch (err) {
        if ((err as Error).name === "AbortError") {
          setMessages((prev) => {
            const asst = prev.find((m) => m.id === assistantMsgId);
            if (asst && !asst.content.trim()) {
              return prev.filter((m) => m.id !== assistantMsgId && m.id !== userMsgId);
            }
            return prev;
          });
        } else {
          const note =
            err instanceof ApiError
              ? err.message
              : "Oops, the tutor hiccupped. Try tapping Hint again!";
          setMessages((prev) =>
            prev.map((m) => (m.id === assistantMsgId && !m.content ? { ...m, content: note } : m))
          );
        }
      } finally {
        if (abortRef.current === controller) {
          abortRef.current = null;
          setStreaming(false);
        }
      }
    },
    [sessionId, question?.id, abortStream]
  );

  const handleRequestHint = () => {
    const nextHint = Math.min(3, hintCount + 1);
    setHintCount(nextHint);
    void sendTutorAction("hint", { hintLevel: nextHint });
  };

  const handleSubmitAnswer = async (val: string) => {
    if (!sessionId || !question || !session || submitting) return;
    setSubmitting(true);
    try {
      const elapsed = Math.max(0, Date.now() - questionStartRef.current);
      const res = await api.gradeAttempt(sessionId, {
        question_id: question.id,
        response: val,
        hints_used: hintCount,
        time_ms: elapsed,
      });
      gradedQuestionIdRef.current = question.id;
      setGradeResult(res);
      setEliminatedOptions(res.eliminated_options ?? []);
      if (!res.is_correct && res.can_retry) {
        setSelectedValue("");
      }
      if (!res.is_retry) {
        setAnsweredCount((c) => c + 1);
      }
      // Auto-open tutor in Learn mode on wrong answer
      if (!res.is_correct && session.mode === "learn") {
        const nextHint = Math.min(3, Math.max(1, hintCount + 1));
        setHintCount(nextHint);
        void sendTutorAction("hint", { hintLevel: nextHint });
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 409 && session.mode === "sprint") {
        // Time ran out on the server; show the summary instead of an error.
        await finishSession(sessionId).catch(() => undefined);
      } else {
        setError(err instanceof Error ? err.message : "Could not grade answer");
      }
    } finally {
      setSubmitting(false);
    }
  };

  submitRef.current = handleSubmitAnswer;

  const handleNext = async () => {
    if (!sessionId || !session || session.ended_at !== null) return;
    try {
      if (answeredCount >= session.target_count) {
        await finishSession(sessionId);
      } else {
        await loadNextQuestion(sessionId);
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        // Time is up or the target is reached: the server has closed the session.
        await finishSession(sessionId).catch(() => undefined);
      } else {
        setError(err instanceof Error ? err.message : "Could not load the next question");
      }
    }
  };

  nextRef.current = handleNext;

  const hintRef = useRef<() => void>(() => undefined);
  hintRef.current = handleRequestHint;

  // Keyboard shortcuts during active practice and mistake review.
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.repeat || e.metaKey || e.ctrlKey || e.altKey || e.isComposing) return;
      if (isTypingInEditable(e.target)) return;
      if (!session) return;

      // Mistake review navigation
      if (session.ended_at !== null) {
        if (!reviewingMistakes) return;
        const missedCount = session.attempts.filter((a) => !a.is_correct).length;
        if (missedCount === 0) return;
        if (e.key === "ArrowLeft" && mistakeIndex > 0) {
          e.preventDefault();
          abortStream();
          setMessages([]);
          setMistakeIndex((i) => Math.max(0, i - 1));
        } else if (e.key === "ArrowRight" && mistakeIndex < missedCount - 1) {
          e.preventDefault();
          abortStream();
          setMessages([]);
          setMistakeIndex((i) => Math.min(missedCount - 1, i + 1));
        } else if (e.key === "Escape") {
          e.preventDefault();
          abortStream();
          setReviewingMistakes(false);
        }
        return;
      }

      if (!question) return;
      const keyLower = e.key.toLowerCase();
      const hintsAllowed = session.mode === "learn" || session.mode === "practice";
      const retryAllowed = Boolean(gradeResult && !gradeResult.is_correct && gradeResult.can_retry);
      const canAnswerNow = (!gradeResult || retryAllowed) && !submitting;

      if (canAnswerNow) {
        if (question.interaction === "mcq" && /^[a-e]$/.test(keyLower)) {
          const optId = keyLower.toUpperCase();
          if (
            question.options.some((o) => o.id === optId) &&
            !eliminatedOptions.includes(optId)
          ) {
            e.preventDefault();
            setSelectedValue(optId);
            void submitRef.current(optId);
          }
          return;
        }
        if (keyLower === "h" && hintsAllowed && hintCount < 3) {
          e.preventDefault();
          hintRef.current();
          return;
        }
      }

      if (gradeResult) {
        if (e.key === "ArrowRight") {
          e.preventDefault();
          void nextRef.current();
          return;
        }
        if (e.key === "Enter" && !retryAllowed && !isEnabledInteractiveControl(e.target)) {
          e.preventDefault();
          void nextRef.current();
        }
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [
    session,
    question,
    gradeResult,
    eliminatedOptions,
    submitting,
    hintCount,
    reviewingMistakes,
    mistakeIndex,
    abortStream,
  ]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-stone-50 text-slate-600">
        Loading your Year 4 session...
      </div>
    );
  }

  if (error || !session) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center space-y-4">
        <h1 className="text-2xl font-extrabold text-slate-900">Something went wrong</h1>
        <p className="text-slate-600">{error ?? "Session could not be found."}</p>
        <Link
          to="/"
          className="inline-flex min-h-[48px] items-center gap-2 rounded-2xl bg-sky-600 px-6 font-bold text-white"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Back to Home
        </Link>
      </div>
    );
  }

  // ---------------- SESSION SUMMARY & MISTAKE REVIEW ----------------
  if (session.ended_at !== null) {
    const missed: AttemptSummary[] = session.attempts.filter((a) => !a.is_correct);
    const pct =
      session.completed_count > 0
        ? Math.round((session.correct_count / session.completed_count) * 100)
        : 0;
    const avgSec = session.avg_time_ms ? (session.avg_time_ms / 1000).toFixed(1) : "0.0";

    if (reviewingMistakes && missed.length > 0) {
      const currentMistake = missed[mistakeIndex] ?? missed[0];
      const snap = currentMistake.question_snapshot;
      return (
        <div className="min-h-screen bg-stone-50">
          <header className="border-b border-stone-200 bg-white">
            <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6">
              <button
                type="button"
                onClick={() => {
                  abortStream();
                  setReviewingMistakes(false);
                }}
                className="inline-flex min-h-[44px] items-center gap-2 rounded-xl px-3 text-sm font-bold text-slate-700 hover:bg-stone-100"
              >
                <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                Back to Summary
              </button>
              <span className="text-sm font-extrabold text-slate-800">
                Mistake {mistakeIndex + 1} of {missed.length}
              </span>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={mistakeIndex === 0}
                  onClick={() => {
                    abortStream();
                    setMessages([]);
                    setMistakeIndex((i) => Math.max(0, i - 1));
                  }}
                  className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-stone-200 px-3.5 text-sm font-bold disabled:opacity-40"
                >
                  <kbd className="hidden sm:inline-block rounded border border-stone-200 bg-stone-50 px-1 py-0.5 font-mono text-[11px] font-semibold text-slate-500">
                    ←
                  </kbd>
                  <span>Prev</span>
                </button>
                <button
                  type="button"
                  disabled={mistakeIndex >= missed.length - 1}
                  onClick={() => {
                    abortStream();
                    setMessages([]);
                    setMistakeIndex((i) => Math.min(missed.length - 1, i + 1));
                  }}
                  className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 text-sm font-bold text-white disabled:opacity-40"
                >
                  <span>Next</span>
                  <kbd className="hidden sm:inline-block rounded border border-slate-600 bg-slate-800 px-1 py-0.5 font-mono text-[11px] font-semibold text-slate-200">
                    →
                  </kbd>
                </button>
              </div>
            </div>
          </header>

          <main className="mx-auto grid max-w-6xl grid-cols-1 lg:grid-cols-12 gap-6 px-4 py-6 sm:px-6">
            <div className="lg:col-span-8 rounded-3xl border border-stone-200 bg-white p-6 space-y-5">
              <div className="flex items-center justify-between">
                <h1 className="text-lg font-extrabold text-slate-900">
                  {currentMistake.skill_title}
                </h1>
                <span className="rounded-full bg-rose-100 px-3 py-1 text-xs font-bold text-rose-900">
                  Your answer: {currentMistake.learner_response} · Correct:{" "}
                  {currentMistake.correct_answer}
                </span>
              </div>

              {snap && <BlockRenderer blocks={snap.prompt} />}

              {snap && snap.options.length > 0 && (
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                  {snap.options.map((opt) => {
                    const isCorrect = opt.id === currentMistake.correct_answer;
                    const isMine = opt.id === currentMistake.learner_response;
                    return (
                      <div
                        key={opt.id}
                        className={`rounded-2xl border-2 p-3 flex flex-col items-center gap-2 ${
                          isCorrect
                            ? "border-emerald-500 bg-emerald-50"
                            : isMine
                            ? "border-rose-400 bg-rose-50"
                            : "border-stone-200 bg-stone-50"
                        }`}
                      >
                        <span className="text-xs font-extrabold">{opt.id}</span>
                        {opt.content.type === "svg" ? (
                          <SvgBlockView block={opt.content} compact />
                        ) : (
                          <span className="text-sm text-center">{opt.content.content}</span>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}

              {snap?.explanation && (
                <div className="rounded-2xl bg-emerald-50 border border-emerald-200 p-4 text-sm text-emerald-950">
                  <strong>Why:</strong> {snap.explanation}
                </div>
              )}

              <button
                type="button"
                onClick={() =>
                  void sendTutorAction("explain_mistake", {
                    targetQuestionId: currentMistake.question_id,
                  })
                }
                className="inline-flex min-h-[48px] items-center gap-2 rounded-2xl bg-indigo-600 px-5 text-sm font-bold text-white hover:bg-indigo-700"
              >
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                Ask Tutor to Explain This Mistake
              </button>
            </div>

            <div className="lg:col-span-4">
              <TutorDrawer
                open={true}
                onClose={() => setDrawerOpen(false)}
                messages={messages}
                streaming={streaming}
                hintCount={0}
                canHint={false}
                onRequestHint={() => {}}
                onSendMessage={(msg) =>
                  void sendTutorAction("freeform", {
                    userMessage: msg,
                    targetQuestionId: currentMistake.question_id,
                  })
                }
              />
            </div>
          </main>
        </div>
      );
    }

    return (
      <div className="min-h-screen bg-stone-50 px-4 py-10">
        <main className="mx-auto max-w-3xl rounded-3xl border border-stone-200 bg-white p-6 sm:p-10 shadow-xs space-y-6">
          <div className="flex items-center gap-4">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-amber-100 text-amber-700">
              <Trophy className="h-8 w-8" aria-hidden="true" />
            </div>
            <div>
              <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900">
                Session Complete!
              </h1>
              <p className="text-sm text-slate-600">
                Year 4 · {session.mode.toUpperCase()} mode · {session.subject_filter.toUpperCase()}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div className="rounded-2xl bg-sky-50 p-4 text-center">
              <div className="text-2xl sm:text-3xl font-extrabold text-sky-900">
                {session.correct_count}/{session.completed_count}
              </div>
              <div className="text-xs font-semibold text-sky-700">Score ({pct}%)</div>
            </div>
            <div className="rounded-2xl bg-emerald-50 p-4 text-center">
              <div className="text-2xl sm:text-3xl font-extrabold text-emerald-900">
                {avgSec}s
              </div>
              <div className="text-xs font-semibold text-emerald-700">Avg per question</div>
            </div>
            <div className="rounded-2xl bg-amber-50 p-4 text-center">
              <div className="text-2xl sm:text-3xl font-extrabold text-amber-900">
                {missed.length}
              </div>
              <div className="text-xs font-semibold text-amber-700">To review</div>
            </div>
          </div>

          <div className="space-y-2">
            <h2 className="text-base font-bold text-slate-800">Questions Practised</h2>
            <ul className="divide-y divide-stone-100 rounded-2xl border border-stone-200">
              {session.attempts.map((a, idx) => (
                <li key={a.id} className="flex items-center justify-between gap-3 px-4 py-3 text-sm">
                  <div className="flex items-center gap-2.5">
                    {a.is_correct ? (
                      <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0" aria-hidden="true" />
                    ) : (
                      <XCircle className="h-5 w-5 text-rose-500 shrink-0" aria-hidden="true" />
                    )}
                    <span className="font-semibold text-slate-800">
                      {idx + 1}. {a.skill_title}
                    </span>
                  </div>
                  <span className="text-xs font-semibold text-slate-500">
                    {(a.time_ms / 1000).toFixed(1)}s
                  </span>
                </li>
              ))}
            </ul>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <Link
              to="/"
              className="inline-flex min-h-[50px] items-center gap-2 rounded-2xl border-2 border-stone-200 bg-white px-6 text-sm font-bold text-slate-800 hover:bg-stone-50"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Back to Home
            </Link>

            {missed.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  setMistakeIndex(0);
                  setMessages([]);
                  setReviewingMistakes(true);
                }}
                className="inline-flex min-h-[50px] items-center gap-2 rounded-2xl bg-indigo-600 px-6 text-sm font-bold text-white hover:bg-indigo-700"
              >
                <RotateCcw className="h-4 w-4" aria-hidden="true" />
                Review Mistakes ({missed.length})
              </button>
            )}
          </div>
        </main>
      </div>
    );
  }

  // ---------------- ACTIVE PRACTICE RUNNER ----------------
  const canHint = session.mode === "learn" || session.mode === "practice";
  const progressPct = Math.min(100, Math.round((answeredCount / session.target_count) * 100));

  return (
    <div className="min-h-screen bg-stone-50 flex flex-col">
      <header className="border-b border-stone-200 bg-white sticky top-0 z-10">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <Link
              to="/"
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl px-3 text-sm font-bold text-slate-700 hover:bg-stone-100"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Home
            </Link>
            <span className="hidden sm:inline-block rounded-full bg-stone-100 px-3 py-1 text-xs font-extrabold uppercase tracking-wide text-slate-700">
              {session.mode}
            </span>
          </div>

          {/* Progress */}
          <div className="flex flex-1 max-w-xs items-center gap-3">
            <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-stone-200" aria-hidden="true">
              <div
                className="h-full rounded-full bg-sky-500 transition-all duration-300"
                style={{ width: `${progressPct}%` }}
              />
            </div>
            <span className="text-xs sm:text-sm font-extrabold text-slate-700 whitespace-nowrap">
              {Math.min(answeredCount + (gradeResult ? 0 : 1), session.target_count)} /{" "}
              {session.target_count}
            </span>
          </div>

          <div className="flex items-center gap-2">
            {isMtc && itemSecondsLeft !== null && (
              <div
                role="timer"
                aria-label={`${itemSecondsLeft} seconds left for this question`}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-sm font-extrabold ${
                  itemSecondsLeft <= 2 ? "bg-rose-100 text-rose-900" : "bg-sky-100 text-sky-950"
                }`}
              >
                {itemSecondsLeft}s
              </div>
            )}
            {session.mode === "sprint" && secondsLeft !== null && (
              <div className="inline-flex items-center gap-1.5 rounded-xl bg-amber-100 px-3 py-2 text-sm font-extrabold text-amber-950">
                <Clock className="h-4 w-4" aria-hidden="true" />
                <span>{formatClock(secondsLeft)}</span>
              </div>
            )}

            {canHint && (
              <button
                type="button"
                onClick={() => setDrawerOpen((o) => !o)}
                aria-expanded={drawerOpen}
                className={`inline-flex min-h-[44px] items-center gap-1.5 rounded-xl px-3.5 text-sm font-bold transition ${
                  drawerOpen
                    ? "bg-indigo-600 text-white"
                    : "border border-indigo-200 bg-indigo-50 text-indigo-800 hover:bg-indigo-100"
                }`}
              >
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                <span className="hidden sm:inline">Tutor</span>
              </button>
            )}

            <button
              type="button"
              onClick={() => sessionId && void finishSession(sessionId)}
              className="min-h-[44px] rounded-xl border border-stone-200 px-3 text-xs sm:text-sm font-bold text-slate-600 hover:bg-stone-100"
            >
              Finish
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <div className={drawerOpen ? "lg:col-span-8" : "lg:col-span-10 lg:col-start-2"}>
              {question && (
                <QuestionStage
                  question={question}
                  mode={session.mode}
                  selectedValue={selectedValue}
                  onChangeValue={setSelectedValue}
                  onSubmitAnswer={(v) => void handleSubmitAnswer(v)}
                  gradeResult={gradeResult}
                  submitting={submitting}
                  canHint={canHint}
                  hintCount={hintCount}
                  eliminatedOptions={eliminatedOptions}
                  onNeedHint={handleRequestHint}
                  onNextQuestion={() => void handleNext()}
                  isLastQuestion={answeredCount >= session.target_count}
                />
              )}
            </div>

            {drawerOpen && (
              <div className="lg:col-span-4 lg:sticky lg:top-20">
                <TutorDrawer
                  open={drawerOpen}
                  onClose={() => setDrawerOpen(false)}
                  messages={messages}
                  streaming={streaming}
                  hintCount={hintCount}
                  canHint={canHint}
                  onRequestHint={handleRequestHint}
                  onSendMessage={(msg) => void sendTutorAction("freeform", { userMessage: msg })}
                />
              </div>
            )}
          </div>
      </main>
    </div>
  );
}

