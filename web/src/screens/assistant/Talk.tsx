/** The questions asked so far, each with what came of it. */
import { useEffect, useRef } from "react";

import type { Choice } from "./answerers";
import type { Turn } from "./conversation";
import { OutcomeView } from "./OutcomeView";

interface Props {
  turns: readonly Turn[];
  choices: readonly Choice[];
  onRefused: () => void;
}

/** A new question, and then its answer, are brought into view. */
function useShowLast(last: Turn | undefined) {
  const element = useRef<HTMLElement>(null);
  const shown = useRef(last);
  useEffect(() => {
    if (last !== shown.current) {
      shown.current = last;
      element.current?.scrollIntoView({ block: "start" });
    }
  }, [last]);
  return element;
}

export function Talk({ turns, choices, onRefused }: Props) {
  const last = turns.at(-1);
  const element = useShowLast(last);
  const refused = last?.outcome.kind === "refused";

  useEffect(() => {
    if (refused) {
      onRefused();
    }
  }, [refused, onRefused]);

  return turns.map((turn) => (
    <section
      key={turn.id}
      ref={turn === last ? element : undefined}
      className="assistant-turn"
      aria-label={`Question: ${turn.question}`}
    >
      <h2>{turn.question}</h2>
      <p className="assistant-from">
        <span>
          {turn.place === "local" ? "▣" : "☁"} {turn.who}
        </span>
        <span>{turn.world}</span>
      </p>
      <OutcomeView turn={turn} last={turn === last} choices={choices} />
    </section>
  ));
}
