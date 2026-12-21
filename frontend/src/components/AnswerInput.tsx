import { useEffect, useRef, useState, type FormEvent } from "react";
import type { GradeResponse, Question } from "../types/api";
import { SvgBlockView } from "./blocks/SvgBlockView";

interface AnswerInputProps {
  question: Question;
  selectedValue: string;
  onChange: (value: string) => void;
  onSubmit: (value: string) => void;
  disabled: boolean;
  gradeResult: GradeResponse | null;
  revealCorrect?: boolean;
  eliminatedOptions?: string[];
}

export function AnswerInput({
  question,
  selectedValue,
  onChange,
  onSubmit,
  disabled,
  gradeResult,
  revealCorrect = true,
  eliminatedOptions = [],
}: AnswerInputProps) {
  const [focused, setFocused] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (question.interaction !== "mcq" && !disabled) {
      inputRef.current?.focus();
    }
  }, [question.id, question.interaction, disabled, eliminatedOptions.length]);

  if (question.interaction === "mcq") {
    const isSvgOptions = question.options.some((o) => o.content.type === "svg");
    const eliminatedSet = new Set(eliminatedOptions);
    const showFinalState = Boolean(gradeResult && revealCorrect);
    return (
      <div
        role="radiogroup"
        aria-label="Answer options"
        className={
          isSvgOptions
            ? "grid grid-cols-2 sm:grid-cols-5 gap-3"
            : "grid grid-cols-1 gap-3"
        }
      >
        {question.options.map((opt) => {
          const isSelected = selectedValue === opt.id;
          const isEliminated = eliminatedSet.has(opt.id);
          const isCorrectOption = showFinalState && gradeResult?.correct_answer === opt.id;
          const isWrongFinal = showFinalState && !gradeResult?.is_correct && (isSelected || isEliminated);
          const optDisabled = disabled || isEliminated;

          let cardClass =
            "border-stone-200 bg-white hover:border-sky-400 hover:bg-sky-50/40 text-slate-800";
          if (isCorrectOption) {
            cardClass = "border-emerald-500 bg-emerald-50 text-emerald-950 ring-2 ring-emerald-200";
          } else if (isEliminated) {
            cardClass = "border-rose-200 bg-rose-50/70 text-rose-400 opacity-70";
          } else if (isWrongFinal) {
            cardClass = "border-rose-400 bg-rose-50 text-rose-950 ring-2 ring-rose-200";
          } else if (showFinalState) {
            cardClass = "border-stone-200 bg-stone-50/60 text-slate-500";
          } else if (isSelected) {
            cardClass = "border-sky-600 bg-sky-50 text-sky-950 ring-2 ring-sky-200";
          }

          return (
            <button
              key={opt.id}
              type="button"
              role="radio"
              aria-checked={isSelected}
              aria-disabled={optDisabled}
              disabled={optDisabled}
              onClick={() => {
                if (optDisabled) return;
                onChange(opt.id);
                onSubmit(opt.id);
              }}
              className={`min-h-[56px] rounded-2xl border-2 p-3.5 text-left transition-all focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-600 disabled:cursor-not-allowed ${
                isSvgOptions ? "flex flex-col items-center gap-2" : "flex items-center gap-4"
              } ${cardClass}`}
            >
              <span
                className={`inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl text-base font-bold ${
                  isCorrectOption
                    ? "bg-emerald-600 text-white"
                    : isEliminated
                    ? "bg-rose-100 text-rose-500 line-through"
                    : isSelected
                    ? "bg-sky-600 text-white"
                    : "bg-stone-100 text-slate-700"
                }`}
              >
                {opt.id}
              </span>
              {opt.content.type === "svg" ? (
                <div className={`relative ${isEliminated ? "opacity-45" : ""}`}>
                  <SvgBlockView block={opt.content} compact />
                  {isEliminated && (
                    <span
                      aria-hidden="true"
                      className="pointer-events-none absolute inset-0 flex items-center justify-center"
                    >
                      <span className="h-0.5 w-4/5 -rotate-12 rounded-full bg-rose-500/80" />
                    </span>
                  )}
                </div>
              ) : (
                <span
                  className={`text-base sm:text-lg font-medium leading-snug ${
                    isEliminated ? "line-through decoration-rose-400 decoration-2" : ""
                  }`}
                >
                  {opt.content.content}
                </span>
              )}
            </button>
          );
        })}
      </div>
    );
  }

  const handleFormSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!selectedValue.trim() || disabled) return;
    onSubmit(selectedValue.trim());
  };

  return (
    <form onSubmit={handleFormSubmit} className="space-y-3">
      <label className="block text-sm font-semibold text-slate-600" htmlFor={`ans-${question.id}`}>
        {question.interaction === "numeric" ? "Type your number answer" : "Type your answer"}
      </label>
      <div className="flex flex-col sm:flex-row gap-3">
        <div
          className={`flex flex-1 items-center rounded-2xl border-2 bg-white px-4 transition-colors ${
            focused ? "border-sky-500 ring-2 ring-sky-100" : "border-stone-300"
          }`}
        >
          {question.unit_label === "£" && (
            <span className="mr-2 text-lg font-bold text-slate-500 select-none">£</span>
          )}
          <input
            ref={inputRef}
            id={`ans-${question.id}`}
            type="text"
            inputMode={question.interaction === "numeric" ? "decimal" : "text"}
            autoComplete="off"
            maxLength={200}
            disabled={disabled}
            value={selectedValue}
            onFocus={() => setFocused(true)}
            onBlur={() => setFocused(false)}
            onChange={(e) => onChange(e.target.value)}
            placeholder={question.interaction === "numeric" ? "e.g. 24" : "Type answer..."}
            className="min-h-[52px] w-full bg-transparent text-lg font-semibold text-slate-900 placeholder:text-slate-400 focus:outline-none disabled:text-slate-500"
          />
          {question.unit_label && question.unit_label !== "£" && (
            <span className="ml-2 rounded-lg bg-stone-100 px-2.5 py-1 text-sm font-semibold text-slate-600 select-none">
              {question.unit_label}
            </span>
          )}
        </div>
        <button
          type="submit"
          disabled={disabled || !selectedValue.trim()}
          className="min-h-[54px] rounded-2xl bg-sky-600 px-7 text-base font-bold text-white shadow-xs transition hover:bg-sky-700 disabled:bg-stone-300 disabled:text-stone-500"
        >
          Check Answer
        </button>
      </div>
      {eliminatedOptions.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-slate-500">
          <span>Already tried:</span>
          {eliminatedOptions.map((wrong) => (
            <span
              key={wrong}
              className="rounded-lg border border-rose-200 bg-rose-50 px-2 py-0.5 text-rose-600 line-through decoration-rose-400"
            >
              {wrong}
            </span>
          ))}
        </div>
      )}
    </form>
  );
}

