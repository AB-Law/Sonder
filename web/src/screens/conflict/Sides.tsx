/** The two versions side by side. A phone shows one at a time. */
import { useState } from "react";

import type { Content } from "../../shared/blocks";
import { compare, type Change } from "../../shared/compare";
import type { StoredText } from "../../shared/storedText";
import { when } from "../../shared/when";
import type { Conflict, Version } from "./conflictApi";
import type { Side } from "./useChoose";

const NAMES: Record<Side, string> = {
  latest: "Saved last",
  other: "The other one",
};

interface MarkedProps {
  content: Content;
  against: Content;
  Text: StoredText;
}

/** One text, with the lines the other does not have highlighted. */
function Marked({ content, against, Text }: MarkedProps) {
  // Read from this side, "back" and "same" are its own blocks.
  const runs = compare(content, against).filter(
    ({ change }: { change: Change }) => change !== "gone",
  );
  return (
    <div className="conflict-text">
      {runs.map((run, index) => {
        const shown = { type: "doc", content: run.blocks };
        // The editor reads its text once, so a new text needs a new one.
        const key = `${String(index)}${JSON.stringify(shown)}`;
        return run.change === "same" ? (
          <Text key={key} content={shown} />
        ) : (
          <mark key={key}>
            <span className="sr-only">In this version only:</span>
            <Text content={shown} />
          </mark>
        );
      })}
    </div>
  );
}

interface ColumnProps {
  side: Side;
  version: Version;
  against: Version;
  Text: StoredText;
  disabled: boolean;
  onKeep: (side: Side) => void;
}

function Column(props: ColumnProps) {
  const { side, version, against, Text, disabled, onKeep } = props;
  const heading = `conflict-${side}`;
  return (
    <section
      className="conflict-side"
      data-side={side}
      aria-labelledby={heading}
    >
      <h2 id={heading}>{NAMES[side]}</h2>
      <p className="conflict-meta">{when(version.created_at)}</p>
      <Marked content={version.content} against={against.content} Text={Text} />
      <button
        type="button"
        className="conflict-keep"
        aria-describedby={heading}
        disabled={disabled}
        onClick={() => {
          onKeep(side);
        }}
      >
        Keep this one
      </button>
    </section>
  );
}

interface Props {
  conflict: Conflict;
  Text: StoredText;
  disabled: boolean;
  onKeep: (side: Side) => void;
}

export function Sides({ conflict, Text, disabled, onKeep }: Props) {
  const [showing, setShowing] = useState<Side>("latest");
  const { latest, other } = conflict;
  const shared = { Text, disabled, onKeep };
  return (
    <>
      <div
        className="conflict-switch"
        role="group"
        aria-label="Which version to read"
      >
        {(["latest", "other"] as const).map((side) => (
          <button
            key={side}
            type="button"
            aria-pressed={showing === side}
            onClick={() => {
              setShowing(side);
            }}
          >
            {NAMES[side]}
          </button>
        ))}
      </div>
      <div className="conflict-sides" data-showing={showing}>
        <Column side="latest" version={latest} against={other} {...shared} />
        <Column side="other" version={other} against={latest} {...shared} />
      </div>
      <p className="conflict-meta">
        Highlighted lines are in one version only.
      </p>
    </>
  );
}
