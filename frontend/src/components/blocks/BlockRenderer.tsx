import type { ContentBlock } from "../../types/api";
import { MatrixBlockView } from "./MatrixBlockView";
import { PassageBlockView } from "./PassageBlockView";
import { SvgBlockView } from "./SvgBlockView";
import { TextBlockView } from "./TextBlockView";

export function BlockRenderer({ blocks }: { blocks: ContentBlock[] }) {
  return (
    <div className="space-y-4">
      {blocks.map((block, idx) => {
        switch (block.type) {
          case "text":
            return <TextBlockView key={idx} block={block} />;
          case "passage":
            return <PassageBlockView key={idx} block={block} />;
          case "svg":
            return (
              <div key={idx} className="flex justify-center py-2">
                <SvgBlockView block={block} />
              </div>
            );
          case "matrix":
            return <MatrixBlockView key={idx} block={block} />;
        }
      })}
    </div>
  );
}

