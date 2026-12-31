import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  BookOpen,
  Calculator,
  Compass,
  Flame,
  Lock,
  LogOut,
  Play,
  Puzzle,
  Shapes,
  Sparkles,
  Timer,
  Users,
} from "lucide-react";
import { api } from "../lib/api";
import type {
  AccountDTO,
  AvatarColor,
  LearnerDTO,
  LearnerSettingsDTO,
  SessionMode,
  SubjectFilter,
} from "../types/api";

const AVATAR_STYLES: Record<AvatarColor, string> = {
  sky: "bg-sky-500 text-white",
  emerald: "bg-emerald-500 text-white",
  amber: "bg-amber-400 text-slate-900",
  violet: "bg-violet-500 text-white",
  rose: "bg-rose-500 text-white",
};

const MODES: {
  id: SessionMode;
  title: string;
  desc: string;
  badge?: string;
  disabled?: boolean;
  icon: typeof Sparkles;
}[] = [
  {
    id: "learn",
    title: "Learn",
    desc: "Untimed with step-by-step hints & gentle retries",
    badge: "Recommended",
    icon: Sparkles,
  },
  {
    id: "practice",
    title: "Practice",
    desc: "Untimed single-try questions with instant explanations",
    icon: Compass,
  },
  {
    id: "sprint",
    title: "Sprint 5m",
    desc: "5-minute timed fluency burst",
    icon: Timer,
  },
  {
    id: "mock",
    title: "Exam Mock",
    desc: "GL & ISEB exam pacing (unlocks with Year 5/6)",
    badge: "Phase 2",
    disabled: true,
    icon: Flame,
  },
];

type SubjectOption = SubjectFilter | "mtc";

const SUBJECTS: {
  id: SubjectOption;
  label: string;
  subtitle?: string;
  icon: typeof BookOpen;
  color: string;
}[] = [
  { id: "all", label: "All Subjects", icon: Sparkles, color: "bg-slate-900 text-white" },
  { id: "maths", label: "Maths", icon: Calculator, color: "bg-sky-100 text-sky-900" },
  { id: "mtc", label: "MTC Tables", subtitle: "25 × 6s", icon: Timer, color: "bg-rose-100 text-rose-900" },
  { id: "english", label: "English", icon: BookOpen, color: "bg-emerald-100 text-emerald-900" },
  { id: "vr", label: "Verbal Reasoning", icon: Puzzle, color: "bg-violet-100 text-violet-900" },
  { id: "nvr", label: "Non-Verbal & Spatial", icon: Shapes, color: "bg-amber-100 text-amber-900" },
];

interface HomeProps {
  account?: AccountDTO | null;
  learners?: LearnerDTO[];
  activeLearnerId?: string | null;
  onSelectLearner?: (learnerId: string) => Promise<void>;
  onSignOut?: () => void;
}

export function Home({
  account,
  learners = [],
  activeLearnerId,
  onSelectLearner,
  onSignOut,
}: HomeProps) {
  const navigate = useNavigate();
  const [mode, setMode] = useState<SessionMode>("learn");
  const [subject, setSubject] = useState<SubjectOption>("all");
  const [targetCount, setTargetCount] = useState<number>(10);
  const [settings, setSettings] = useState<LearnerSettingsDTO | null>(null);
  const [switchingLearner, setSwitchingLearner] = useState(false);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const isMtc = subject === "mtc";

  const activeLearner =
    learners.find((lr) => lr.id === activeLearnerId) ?? learners[0] ?? null;

  useEffect(() => {
    document.title = "Home | BrightSpark 11+ (Year 4)";
    api
      .getSettings()
      .then((s) => setSettings(s))
      .catch(() => {
        // Non-blocking
      });
  }, [activeLearnerId]);

  const handleSelectLearner = async (learnerId: string) => {
    if (!onSelectLearner || learnerId === activeLearner?.id || switchingLearner) return;
    setSwitchingLearner(true);
    setError(null);
    try {
      await onSelectLearner(learnerId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not switch learner profile");
    } finally {
      setSwitchingLearner(false);
    }
  };

  const handleSelectSubject = (next: SubjectOption) => {
    setSubject(next);
    if (next === "mtc") {
      setMode("sprint");
    }
  };

  const handleStart = async () => {
    setStarting(true);
    setError(null);
    try {
      const session = isMtc
        ? await api.createSession({
            mode: "sprint",
            year_band: "Y4",
            subject_filter: "maths",
            preset: "mtc",
            target_count: 25,
            exam_board: settings?.exam_board_focus ?? "GL",
          })
        : await api.createSession({
            mode,
            year_band: "Y4",
            subject_filter: subject,
            target_count: targetCount,
            exam_board: settings?.exam_board_focus ?? "GL",
          });
      navigate(`/practice/${session.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start session");
      setStarting(false);
    }
  };

  return (
    <div className="min-h-screen bg-stone-50">
      <header className="border-b border-stone-200/80 bg-white/90 backdrop-blur-xs">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-amber-400 text-slate-900 shadow-xs">
              <Sparkles className="h-6 w-6" aria-hidden="true" />
            </div>
            <div>
              <span className="block text-lg font-extrabold tracking-tight text-slate-900">
                BrightSpark 11+
              </span>
              <span className="block text-xs font-semibold text-slate-500">
                {account?.display_name
                  ? `${account.display_name} · Year 4 11+ Foundation`
                  : "UK Key Stage 2 & 11+ Foundation"}
              </span>
            </div>
          </div>

          <nav aria-label="Primary" className="flex items-center gap-2">
            <Link
              to="/parent"
              className="inline-flex min-h-[48px] items-center gap-2 rounded-2xl border border-stone-200 bg-stone-50 px-4 text-sm font-bold text-slate-700 transition hover:bg-stone-100"
            >
              <Lock className="h-4 w-4 text-slate-500" aria-hidden="true" />
              Parent Dashboard
            </Link>
            {onSignOut && (
              <button
                type="button"
                onClick={async () => {
                  await api.appLogout().catch(() => undefined);
                  onSignOut();
                }}
                title="Sign out"
                className="inline-flex min-h-[48px] items-center gap-1.5 rounded-2xl border border-stone-200 bg-white px-3.5 text-sm font-bold text-slate-600 transition hover:bg-stone-100"
              >
                <LogOut className="h-4 w-4 text-slate-500" aria-hidden="true" />
                <span className="hidden sm:inline">Sign out</span>
              </button>
            )}
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6 sm:py-10 space-y-8">
        {/* Hero + Learner Switcher + Year Band Selector */}
        <section className="rounded-3xl border border-stone-200 bg-white p-6 sm:p-8 shadow-xs space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="space-y-1.5">
              <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900">
                {activeLearner
                  ? `Ready to practice, ${activeLearner.name}?`
                  : "Ready for today's practice?"}
              </h1>
              <p className="text-base text-slate-600">
                Calm, step-by-step Year 4 11+ puzzles across Maths, English, VR, and Non-Verbal Reasoning.
              </p>
            </div>

            <div className="inline-flex items-center gap-1.5 rounded-2xl bg-stone-100 p-1.5" role="group" aria-label="Year band">
              <span className="rounded-xl bg-white px-4 py-2 text-sm font-extrabold text-slate-900 shadow-xs">
                Year 4
              </span>
              <span
                className="rounded-xl px-3 py-2 text-xs font-semibold text-slate-400"
                title="Unlocks in Phase 2"
              >
                Year 5 · Soon
              </span>
              <span
                className="rounded-xl px-3 py-2 text-xs font-semibold text-slate-400"
                title="Unlocks in Phase 3"
              >
                Year 6 · Soon
              </span>
            </div>
          </div>

          {learners.length > 0 && (
            <div className="flex flex-wrap items-center gap-2.5 border-t border-stone-100 pt-4">
              <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-500">
                <Users className="h-3.5 w-3.5" aria-hidden="true" />
                {learners.length > 1 ? "Who is practising?" : "Practising as"}
              </span>
              <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Learner profile">
                {learners.map((lr) => {
                  const isActive = lr.id === activeLearner?.id;
                  const initial = (lr.name.trim()[0] || "L").toUpperCase();
                  return (
                    <button
                      key={lr.id}
                      type="button"
                      disabled={switchingLearner || learners.length === 1}
                      onClick={() => void handleSelectLearner(lr.id)}
                      aria-pressed={isActive}
                      className={`inline-flex min-h-[42px] items-center gap-2 rounded-2xl border-2 pl-2 pr-3.5 text-sm font-bold transition ${
                        isActive
                          ? "border-sky-600 bg-sky-50 text-slate-900 shadow-xs"
                          : "border-stone-200 bg-white text-slate-600 hover:border-sky-300 hover:text-slate-900"
                      } ${learners.length === 1 ? "cursor-default" : ""}`}
                    >
                      <span
                        className={`inline-flex h-7 w-7 items-center justify-center rounded-xl text-xs font-extrabold ${
                          AVATAR_STYLES[lr.avatar_color] ?? AVATAR_STYLES.sky
                        }`}
                      >
                        {initial}
                      </span>
                      <span>{lr.name}</span>
                    </button>
                  );
                })}
              </div>
              {learners.length === 1 && (
                <Link
                  to="/parent"
                  className="ml-auto text-xs font-bold text-sky-700 hover:underline"
                >
                  + Add sibling profile in Parent Dashboard
                </Link>
              )}
            </div>
          )}
        </section>

        {/* Step 1: Mode Selector */}
        <section className="space-y-3" aria-labelledby="mode-heading">
          <h2 id="mode-heading" className="text-lg font-bold text-slate-800">
            1. Pick your mode
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
            {MODES.map((m) => {
              const Icon = m.icon;
              const selected = mode === m.id;
              return (
                <button
                  key={m.id}
                  type="button"
                  disabled={m.disabled}
                  onClick={() => setMode(m.id)}
                  aria-pressed={selected}
                  className={`flex min-h-[124px] flex-col justify-between rounded-3xl border-2 p-5 text-left transition ${
                    m.disabled
                      ? "border-stone-200 bg-stone-100/70 text-slate-400 cursor-not-allowed"
                      : selected
                      ? "border-sky-600 bg-sky-50/70 ring-2 ring-sky-200"
                      : "border-stone-200 bg-white hover:border-sky-300"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`inline-flex h-10 w-10 items-center justify-center rounded-xl ${
                        m.disabled
                          ? "bg-stone-200 text-slate-400"
                          : selected
                          ? "bg-sky-600 text-white"
                          : "bg-stone-100 text-slate-700"
                      }`}
                    >
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </span>
                    {m.badge && (
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                          m.disabled
                            ? "bg-stone-200 text-slate-500"
                            : "bg-amber-100 text-amber-900"
                        }`}
                      >
                        {m.badge}
                      </span>
                    )}
                  </div>
                  <div className="mt-3">
                    <div className="text-base font-extrabold text-slate-900">{m.title}</div>
                    <p className="mt-1 text-xs leading-relaxed text-slate-600">{m.desc}</p>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        {/* Step 2: Subject Selector */}
        <section className="space-y-3" aria-labelledby="subject-heading">
          <h2 id="subject-heading" className="text-lg font-bold text-slate-800">
            2. Choose a subject
          </h2>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {SUBJECTS.map((s) => {
              const Icon = s.icon;
              const selected = subject === s.id;
              return (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => handleSelectSubject(s.id)}
                  aria-pressed={selected}
                  title={
                    s.id === "mtc"
                      ? "Year 4 Multiplication Tables Check: 25 multiplication facts from the 2–12 tables, 6 seconds each"
                      : undefined
                  }
                  className={`flex min-h-[86px] flex-col items-center justify-center gap-2 rounded-3xl border-2 p-4 text-center transition ${
                    selected
                      ? "border-sky-600 bg-sky-50 ring-2 ring-sky-200"
                      : "border-stone-200 bg-white hover:border-sky-300"
                  }`}
                >
                  <span className={`inline-flex h-10 w-10 items-center justify-center rounded-xl ${s.color}`}>
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </span>
                  <span className="text-sm font-bold text-slate-800">{s.label}</span>
                  {s.subtitle && (
                    <span className="text-[11px] font-semibold text-slate-500">{s.subtitle}</span>
                  )}
                </button>
              );
            })}
          </div>
        </section>

        {/* Step 3: Length & Start */}
        <section className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4 rounded-3xl border border-stone-200 bg-white p-5 sm:p-6 shadow-xs">
          {isMtc ? (
            <div className="flex flex-wrap items-center gap-2.5 text-sm font-semibold text-slate-700">
              <span className="rounded-xl bg-rose-100 px-3 py-1.5 text-xs font-extrabold text-rose-900">
                25 × 6s Sprint
              </span>
              <span>
                Year 4 Multiplication Tables Check (2–12 tables, 6 seconds per question).
              </span>
            </div>
          ) : (
            <div className="flex flex-wrap items-center gap-3">
              <span className="text-sm font-bold text-slate-700">Questions:</span>
              {[5, 10, 15].map((n) => (
                <button
                  key={n}
                  type="button"
                  onClick={() => setTargetCount(n)}
                  aria-pressed={targetCount === n}
                  className={`min-h-[48px] min-w-[56px] rounded-2xl border-2 px-4 text-sm font-extrabold transition ${
                    targetCount === n
                      ? "border-sky-600 bg-sky-600 text-white"
                      : "border-stone-200 bg-stone-50 text-slate-700 hover:border-sky-300"
                  }`}
                >
                  {n}
                </button>
              ))}
            </div>
          )}

          <button
            type="button"
            disabled={starting || switchingLearner}
            onClick={handleStart}
            className="inline-flex min-h-[56px] shrink-0 items-center justify-center gap-2.5 rounded-2xl bg-sky-600 px-8 text-lg font-extrabold text-white shadow-sm transition hover:bg-sky-700 disabled:opacity-60"
          >
            <Play className="h-5 w-5 fill-current" aria-hidden="true" />
            {starting ? "Starting..." : isMtc ? "Start MTC Check" : "Start Session"}
          </button>
        </section>

        {error && (
          <div role="alert" className="rounded-2xl border border-rose-300 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-900">
            {error}
          </div>
        )}
      </main>
    </div>
  );
}
