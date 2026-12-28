/** The chosen version, with what restoring it would change marked. */
import type { ReactNode } from "react";

import type { StoredText } from "../../shared/storedText";
import type { Content } from "../../shared/blocks";
import { compare, type Change, type Run } from "../../shared/compare";

function Marked({ change, children }: { change: Change; children: ReactNode }) {
  if (change === "back") {
    return (
      <ins>
        <span className="sr-only">Restoring brings this back:</span>
        {children}
      </ins>
    );
  }
  if (change === "gone") {
    return (
      <del>
        <span className="sr-only">Restoring takes this away:</span>
        {children}
      </del>
    );
  }
  return <div>{children}</div>;
}

interface Props {
  old: Content;
  /** Null shows the old text alone. */
  now: Content | null;
  Text: StoredText;
}

export function Preview({ old, now, Text }: Props) {
  const runs: Run[] = now
    ? compare(old, now)
    : [{ change: "same", blocks: [] }];
  return (
    <div className="history-text">
      {runs.map((run, index) => {
        const content = now ? { type: "doc", content: run.blocks } : old;
        return (
          // The editor reads its text once, so a new text needs a new one.
          <Marked
            key={`${String(index)}${JSON.stringify(content)}`}
            change={run.change}
          >
            <Text content={content} />
          </Marked>
        );
      })}
    </div>
  );
}
