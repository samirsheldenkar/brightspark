import { useEffect, useRef, useState, type FormEvent } from "react";
import { Lightbulb, Send, Sparkles, X } from "lucide-react";

export interface TutorMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  source?: string;
}

interface TutorDrawerProps {
  open: boolean;
  onClose: () => void;
  messages: TutorMessage[];
  streaming: boolean;
  hintCount: number;
  canHint: boolean;
  onRequestHint: () => void;
  onSendMessage: (msg: string) => void;
  disabled?: boolean;
}

function renderFormattedText(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return <em key={idx}>{part.slice(1, -1)}</em>;
    }
    return <span key={idx}>{part}</span>;
  });
}

export function TutorDrawer({
  open,
  onClose,
  messages,
  streaming,
  hintCount,
  canHint,
  onRequestHint,
  onSendMessage,
  disabled = false,
}: TutorDrawerProps) {
  const [draft, setDraft] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streaming]);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!draft.trim() || streaming || disabled) return;
    onSendMessage(draft.trim());
    setDraft("");
  };

  if (!open) return null;

  return (
    <aside
      aria-label="BrightSpark Socratic Tutor"
      className="flex h-full flex-col rounded-3xl border border-indigo-100 bg-white shadow-sm overflow-hidden"
    >
      <div className="flex items-center justify-between border-b border-indigo-100 bg-indigo-50/70 px-5 py-3.5">
        <div className="flex items-center gap-2.5">
          <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white">
            <Sparkles className="h-5 w-5" aria-hidden="true" />
          </span>
          <div>
            <h2 className="text-base font-bold text-indigo-950">BrightSpark Tutor</h2>
            <p className="text-xs text-indigo-700">Step-by-step Year 4 hints</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close tutor panel"
          className="inline-flex h-10 w-10 items-center justify-center rounded-xl text-indigo-700 hover:bg-indigo-100"
        >
          <X className="h-5 w-5" aria-hidden="true" />
        </button>
      </div>

      <div
        className="flex-1 space-y-3 overflow-y-auto p-4 min-h-[220px] max-h-[460px] lg:max-h-none"
        aria-live="polite"
      >
        {messages.length === 0 ? (
          <div className="rounded-2xl bg-stone-50 p-4 text-sm leading-relaxed text-slate-600">
            Stuck on a tricky step? Tap <strong>Next Hint</strong> for a gentle nudge without giving
            away the answer!
          </div>
        ) : (
          messages.map((m) => (
            <div
              key={m.id}
              className={`rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                m.role === "user"
                  ? "ml-6 bg-sky-600 text-white"
                  : "mr-4 border border-indigo-100 bg-indigo-50/60 text-slate-800"
              }`}
            >
              <p className="whitespace-pre-wrap">{renderFormattedText(m.content)}</p>
            </div>
          ))
        )}
        {streaming && (
          <div className="inline-flex items-center gap-2 rounded-full bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700">
            <span className="h-2 w-2 animate-pulse rounded-full bg-indigo-500" />
            Thinking...
          </div>
        )}
        <div ref={endRef} />
      </div>

      <div className="border-t border-stone-100 bg-stone-50/60 p-3.5 space-y-2.5">
        {canHint && (
          <button
            type="button"
            disabled={streaming || disabled || hintCount >= 3}
            onClick={onRequestHint}
            className="flex min-h-[48px] w-full items-center justify-center gap-2 rounded-2xl border-2 border-amber-300 bg-amber-50 px-4 text-sm font-bold text-amber-900 transition hover:bg-amber-100 disabled:opacity-50"
          >
            <Lightbulb className="h-4 w-4" aria-hidden="true" />
            {hintCount >= 3 ? "All 3 hints shown" : `Give me Hint ${hintCount + 1} of 3`}
          </button>
        )}

        <form onSubmit={handleSubmit} className="flex gap-2">
          <label htmlFor="tutor-chat-input" className="sr-only">
            Ask the tutor a question
          </label>
          <input
            id="tutor-chat-input"
            type="text"
            value={draft}
            maxLength={500}
            disabled={streaming || disabled}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="Ask why or how..."
            className="min-h-[48px] flex-1 rounded-2xl border border-stone-300 bg-white px-3.5 text-sm text-slate-800 placeholder:text-slate-400 focus:border-indigo-500"
          />
          <button
            type="submit"
            disabled={streaming || disabled || !draft.trim()}
            aria-label="Send message to tutor"
            className="inline-flex min-h-[48px] min-w-[48px] items-center justify-center rounded-2xl bg-indigo-600 text-white transition hover:bg-indigo-700 disabled:bg-stone-300"
          >
            <Send className="h-4 w-4" aria-hidden="true" />
          </button>
        </form>
      </div>
    </aside>
  );
}

