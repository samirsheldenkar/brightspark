import type { TextBlock } from "../../types/api";

/** Renders plain text with lightweight **bold** emphasis and alphabet strip styling. */
export function TextBlockView({ block }: { block: TextBlock }) {
  const isAlphabetStrip = block.content.startsWith("Alphabet strip:");
  if (isAlphabetStrip) {
    const strip = block.content.replace("Alphabet strip:", "").trim();
    const pairs = Array.from(strip.matchAll(/([A-Z])\((\d+)\)/g), (m) => ({
      letter: m[1],
      num: Number(m[2]),
    }));

    return (
      <div
        className="rounded-2xl border border-indigo-200 bg-indigo-50/70 px-2.5 py-2.5 sm:px-3 text-indigo-950"
        aria-label="A to Z alphabet reference strip"
      >
        <div className="mb-2 text-[11px] font-sans font-semibold uppercase tracking-wider text-indigo-700">
          Alphabet Reference Strip
        </div>
        {pairs.length > 0 ? (
          <div className="grid grid-cols-[repeat(13,minmax(0,1fr))] sm:grid-cols-[repeat(26,minmax(0,1fr))] gap-x-0.5 gap-y-1.5">
            {pairs.map(({ letter, num }) => {
              const isAnchor = num % 5 === 0;
              return (
                <div
                  key={letter}
                  className={`flex flex-col items-center justify-center rounded-md border py-1 ${
                    isAnchor
                      ? "border-indigo-300/80 bg-indigo-100/90"
                      : "border-indigo-100 bg-white/90"
                  }`}
                >
                  <span className="text-xs font-extrabold leading-none text-indigo-950">
                    {letter}
                  </span>
                  <span className="mt-1 text-[10px] font-semibold leading-none tabular-nums text-indigo-600">
                    {num}
                  </span>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="font-mono text-xs sm:text-sm tracking-wide">{strip}</div>
        )}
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

