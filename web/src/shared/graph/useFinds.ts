/** "Show what AI found": reads the finds for the notes drawn. */
import { useEffect, useMemo, useState } from "react";

import { graphGraphFinds, type Finds } from "../../api/client";
import type { Filters } from "./filters";
import { askedFor, hidesFinds, withFinds } from "./finds";
import type { Graph } from "./model";

interface Answer {
  /** The graph they were read for. */
  graph: Graph;
  finds: Finds | "failed";
}

function useAnswer(graph: Graph, wanted: boolean): Answer | null {
  const [answer, setAnswer] = useState<Answer | null>(null);
  useEffect(() => {
    if (!wanted) {
      return;
    }
    let late = false;
    void graphGraphFinds({ body: askedFor(graph) }).then(({ data }) => {
      if (!late) {
        setAnswer({ graph, finds: data ?? "failed" });
      }
    });
    return () => {
      late = true;
    };
  }, [graph, wanted]);
  return wanted ? answer : null;
}

/** What to say about them, or "" when the drawing says it. */
function sayFinds(graph: Graph, answer: Answer | null, shown: Graph): string {
  if (answer?.finds === "failed") {
    return "What AI found did not load.";
  }
  // Still on the way.
  if (answer?.graph !== graph) {
    return "";
  }
  const drawn = shown.notes.length - graph.notes.length;
  const left = answer.finds.total - drawn;
  if (left > 0) {
    return `${String(left)} more found by AI do not fit in this drawing.`;
  }
  return drawn === 0 ? "AI found nothing without a note here." : "";
}

function saying(
  graph: Graph,
  shown: Graph,
  answer: Answer | null,
  hidden: boolean,
): string {
  if (hidden) {
    return "What AI found is hidden by these filters.";
  }
  if (askedFor(graph).note_ids.length > 0) {
    return sayFinds(graph, answer, shown);
  }
  return graph.notes.length > 0
    ? "Open a group to see what AI found in it."
    : "";
}

/** The graph to draw, with the finds if the switch is on. */
export function useFinds(graph: Graph, filters: Filters) {
  // Off whenever a graph opens.
  const [on, show] = useState(false);
  const hidden = hidesFinds(filters);
  const empty = askedFor(graph).note_ids.length === 0;
  const answer = useAnswer(graph, on && !hidden && !empty);
  const finds = answer?.finds;
  // Kept while the next are read, so the dots do not blink.
  const shown = useMemo(
    () => (finds && finds !== "failed" ? withFinds(graph, finds) : graph),
    [graph, finds],
  );
  const said = on ? saying(graph, shown, answer, hidden) : "";
  return { graph: shown, said, on, show };
}
