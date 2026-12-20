import type { TextBlock } from "../../types/api";

/** Renders plain text with lightweight **bold** emphasis and alphabet strip styling. */
export function TextBlockView({ block }: { block: TextBlock }) {
  const isAlphabetStrip = block.content.startsWith("Alphabet strip:");
  if (isAlphabetStrip) {
    const strip = block.content.replace("Alphabet strip:", "").trim();
    return (
      <div
        className="rounded-xl border border-indigo-200 bg-indigo-50/70 px-4 py-3 font-mono text-xs sm:text-sm tracking-wide text-indigo-950 overflow-x-auto"
        aria-label="A to Z alphabet reference strip"
      >
        <div className="mb-1 text-[11px] font-sans font-semibold uppercase tracking-wider text-indigo-700">
          Alphabet Reference Strip
        </div>
        <div className="whitespace-nowrap">{strip}</div>
      </div>
    );
  }

  const lines = block.content.split("\n");
  return (
    <div className="space-y-2 text-base sm:text-lg leading-relaxed text-slate-800">
      {lines.map((line, idx) => {
        if (!line.trim()) return <div key={idx} className="h-1" />;
        const parts = line.split(/(\*\*[^*]+\*\*)/g);
        return (
          <p key={idx}>
            {parts.map((part, pIdx) =>
              part.startsWith("**") && part.endsWith("**") ? (
                <mark
                  key={pIdx}
                  className="rounded bg-amber-100 px-1.5 py-0.5 font-bold text-slate-900"
                >
                  {part.slice(2, -2)}
                </mark>
              ) : (
                <span key={pIdx}>{part}</span>
              )
            )}
          </p>
        );
      })}
    </div>
  );
}

