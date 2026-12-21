import { ArrowRight, CheckCircle2, Lightbulb, XCircle } from "lucide-react";
import type { GradeResponse, Question, SessionMode } from "../types/api";
import { AnswerInput } from "./AnswerInput";
import { BlockRenderer } from "./blocks/BlockRenderer";

function retrySuccessMessage(attemptNumber: number): string {
  if (attemptNumber <= 1) return "Brilliant work! That's spot on.";
  if (attemptNumber === 2) return "Well done—you got it on your second try!";
  if (attemptNumber === 3) return "Well done—you got it on your third try!";
  return `Well done—you got it on try ${attemptNumber}!`;
}

const SUBJECT_BADGE: Record<string, string> = {
  maths: "bg-sky-100 text-sky-900",
  english: "bg-emerald-100 text-emerald-900",
  vr: "bg-violet-100 text-violet-900",
  nvr: "bg-amber-100 text-amber-900",
};

const SUBJECT_LABEL: Record<string, string> = {
  maths: "Maths",
  english: "English",
  vr: "Verbal Reasoning",
  nvr: "Non-Verbal & Spatial",
};

interface QuestionStageProps {
  question: Question;
  mode: SessionMode;
  selectedValue: string;
  onChangeValue: (val: string) => void;
  onSubmitAnswer: (val: string) => void;
  gradeResult: GradeResponse | null;
  submitting: boolean;
  canHint: boolean;
  hintCount: number;
  eliminatedOptions: string[];
  onNeedHint: () => void;
  onNextQuestion: () => void;
  isLastQuestion: boolean;
}

export function QuestionStage({
  question,
  mode,
  selectedValue,
  onChangeValue,
  onSubmitAnswer,
  gradeResult,
  submitting,
  canHint,
  hintCount,
  eliminatedOptions,
  onNeedHint,
  onNextQuestion,
  isLastQuestion,
}: QuestionStageProps) {
  const canRetry = Boolean(gradeResult && !gradeResult.is_correct && gradeResult.can_retry);
  const locked = Boolean(gradeResult && !canRetry) || submitting;
  const triesRemaining =
    canRetry && gradeResult ? Math.max(0, gradeResult.max_attempts - gradeResult.attempt_number) : 0;

  return (
    <section
      aria-label="Current question"
      className="rounded-3xl border border-stone-200 bg-white p-5 sm:p-8 shadow-xs space-y-6"
    >
      {/* Skill header */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`rounded-full px-3 py-1 text-xs font-bold uppercase tracking-wide ${
              SUBJECT_BADGE[question.subject] ?? "bg-stone-100 text-slate-800"
            }`}
          >
            {SUBJECT_LABEL[question.subject] ?? question.subject}
          </span>
          <span className="text-sm font-semibold text-slate-600">
            {question.skill_title ?? question.skill_id}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {typeof question.metadata?.stretch_year === "string" && (
            <span className="rounded-full bg-indigo-100 px-3 py-1 text-xs font-bold text-indigo-900">
              {question.metadata.stretch_year.replace("Y", "Year ")} Stretch
            </span>
          )}
          <span className="rounded-full bg-stone-100 px-3 py-1 text-xs font-semibold text-slate-600">
            Year 4 · Level {question.difficulty}
          </span>
        </div>
      </div>

      {/* Polymorphic prompt blocks */}
      <BlockRenderer blocks={question.prompt} />

      {/* Interactive answer input */}
      <AnswerInput
        question={question}
        selectedValue={selectedValue}
        onChange={onChangeValue}
        onSubmit={onSubmitAnswer}
        disabled={locked}
        gradeResult={gradeResult}
        revealCorrect={!canRetry}
        eliminatedOptions={eliminatedOptions}
      />
      {question.interaction === "mcq" && !locked && (
        <p className="hidden sm:block text-xs font-medium text-slate-400">
          Tip: Press <kbd className="rounded border border-stone-200 bg-stone-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-600">A</kbd>–
          <kbd className="rounded border border-stone-200 bg-stone-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-600">
            {question.options[question.options.length - 1]?.id ?? "E"}
          </kbd>{" "}
          to pick {eliminatedOptions.length > 0 ? "another option" : "an answer"}
          {canHint ? ", or H for a hint" : ""}.
        </p>
      )}

      {/* Feedback Banner */}
      {gradeResult && (
        <div
          aria-live="polite"
          className={`rounded-2xl border-2 p-4 sm:p-5 space-y-2 ${
            gradeResult.is_correct
              ? "border-emerald-300 bg-emerald-50 text-emerald-950"
              : "border-rose-300 bg-rose-50 text-rose-950"
          }`}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              {gradeResult.is_correct ? (
                <CheckCircle2 className="h-6 w-6 shrink-0 text-emerald-600" aria-hidden="true" />
              ) : (
                <XCircle className="h-6 w-6 shrink-0 text-rose-600" aria-hidden="true" />
              )}
              <p className="text-base sm:text-lg font-bold">
                {gradeResult.is_correct
                  ? retrySuccessMessage(gradeResult.attempt_number)
                  : gradeResult.distractor_tag === "mtc_time_out"
                  ? "Time's up! Each question gets 6 seconds."
                  : canRetry
                  ? question.interaction === "mcq"
                    ? "Not quite—pick another option from the remaining choices!"
                    : "Not quite—have another go!"
                  : "Not quite yet—let's check the clue together."}
              </p>
            </div>
            {canRetry && triesRemaining > 0 && (
              <span className="rounded-full bg-rose-100 px-3 py-1 text-xs font-bold text-rose-900">
                {triesRemaining} {triesRemaining === 1 ? "try" : "tries"} left
              </span>
            )}
          </div>
          {!gradeResult.is_correct && !canRetry && mode === "learn" && gradeResult.correct_answer && (
            <p className="text-sm font-semibold">
              That was your last try, so here is the answer: {gradeResult.correct_answer}.
            </p>
          )}
          {gradeResult.explanation && (
            <p className="text-sm sm:text-base leading-relaxed">{gradeResult.explanation}</p>
          )}
          {!gradeResult.is_correct && canRetry && gradeResult.distractor_label && (
            <p className="text-sm text-rose-900">
              <strong>Clue:</strong> {gradeResult.distractor_label}.
            </p>
          )}
        </div>
      )}

      {/* Action Footer */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-stone-100">
        {canHint ? (
          <button
            type="button"
            onClick={onNeedHint}
            className="inline-flex min-h-[48px] items-center gap-2 rounded-2xl border-2 border-amber-300 bg-amber-50 px-5 text-sm sm:text-base font-bold text-amber-900 transition hover:bg-amber-100"
          >
            <Lightbulb className="h-5 w-5" aria-hidden="true" />
            <span>{hintCount > 0 ? `Need another hint? (${hintCount}/3)` : "Need a hint?"}</span>
            <kbd className="hidden sm:inline-block rounded-md border border-amber-300/80 bg-white/70 px-1.5 py-0.5 font-mono text-xs font-semibold text-amber-800">
              H
            </kbd>
          </button>
        ) : (
          <div />
        )}

        <div className="flex flex-wrap items-center gap-3">
          {gradeResult && (
            <button
              type="button"
              onClick={onNextQuestion}
              className="inline-flex min-h-[50px] items-center gap-2 rounded-2xl bg-slate-900 px-6 text-base font-bold text-white shadow-xs transition hover:bg-slate-800"
            >
              <span>{isLastQuestion ? "See Summary" : "Next Question"}</span>
              <ArrowRight className="h-5 w-5" aria-hidden="true" />
              <kbd className="hidden sm:inline-block rounded-md border border-slate-600 bg-slate-800 px-1.5 py-0.5 font-mono text-xs font-semibold text-slate-200">
                →
              </kbd>
            </button>
          )}
        </div>
      </div>
    </section>
  );
}

