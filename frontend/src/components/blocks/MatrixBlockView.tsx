import type { MatrixBlock } from "../../types/api";
import { SvgBlockView } from "./SvgBlockView";

export function MatrixBlockView({ block }: { block: MatrixBlock }) {
  const ordered = [...block.cells].sort((a, b) => (a.row !== b.row ? a.row - b.row : a.col - b.col));

  return (
    <div className="flex justify-center py-2">
      <div
        className="grid gap-3 items-center justify-items-center"
        style={{
          gridTemplateColumns: `repeat(${block.cols}, minmax(0, auto))`,
        }}
        role="group"
        aria-label={`${block.rows} by ${block.cols} pattern grid`}
      >
        {ordered.map((cell) => {
          const key = `${cell.row}-${cell.col}`;
          if (cell.content === null) {
            return (
              <div
                key={key}
                className="flex h-24 w-24 sm:h-28 sm:w-28 items-center justify-center rounded-xl border-2 border-dashed border-sky-400 bg-sky-50 text-3xl font-extrabold text-sky-700"
                aria-label="Missing figure"
              >
                ?
              </div>
            );
          }
          if (cell.content.type === "text") {
            return (
              <div
                key={key}
                className="flex h-12 w-10 items-center justify-center text-2xl font-bold text-slate-500"
              >
                {cell.content.content}
              </div>
            );
          }
          return (
            <div key={key} className="flex items-center justify-center">
              <SvgBlockView block={cell.content} compact />
            </div>
          );
        })}
      </div>
    </div>
  );
}

