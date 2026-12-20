import type { PassageBlock } from "../../types/api";

export function PassageBlockView({ block }: { block: PassageBlock }) {
  const highlighted = new Set(block.highlight_lines);
  return (
    <article
      className="rounded-2xl border border-stone-200 bg-amber-50/40 p-5 sm:p-6 shadow-xs max-h-80 overflow-y-auto"
      aria-label={`Reading passage: ${block.title}`}
    >
      <h3 className="mb-3 text-lg sm:text-xl font-bold text-slate-900">{block.title}</h3>
      <div className="space-y-3 text-[15px] sm:text-base leading-7 text-slate-800">
        {block.paragraphs.map((para, idx) => {
          const paraNum = idx + 1;
          const isHl = highlighted.has(paraNum);
          return (
            <div
              key={paraNum}
              className={`flex gap-3 rounded-lg px-2.5 py-1.5 transition-colors ${
                isHl ? "bg-amber-100/70 ring-1 ring-amber-300/60" : ""
              }`}
            >
              {block.numbered_lines && (
                <span
                  className="mt-1 inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-stone-200/80 text-xs font-semibold text-slate-600 select-none"
                  aria-hidden="true"
                >
                  {paraNum}
                </span>
              )}
              <p className="flex-1">{para}</p>
            </div>
          );
        })}
      </div>
    </article>
  );
}

