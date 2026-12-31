/** What is chosen, and where the focus goes back to when it is closed. */
import { useRef, useState } from "react";

import type { Graph, OnPick, Picked } from "./model";

/** A group has no panel: choosing it opens it. */
export function usePicked(graph: Graph, onGroup?: (groupId: string) => void) {
  const [picked, setPicked] = useState<Picked | null>(null);
  const opener = useRef<HTMLElement | null>(null);
  const pick: OnPick = (chosen, from) => {
    if (graph.notes.some((note) => note.id === chosen.id && note.group)) {
      setPicked(null);
      onGroup?.(chosen.id);
      return;
    }
    opener.current = from;
    setPicked(chosen);
  };
  return {
    picked,
    pick,
    close: () => {
      setPicked(null);
      if (opener.current?.isConnected) {
        opener.current.focus();
      }
    },
  };
}
