import { useEffect, useRef, useState } from "react";

import type { Thought } from "./inboxApi";

/** The Sort button now at that place, or the heading when none is left. */
function focusPlace(main: HTMLElement | null, place: number) {
  const buttons = main?.querySelectorAll<HTMLElement>(
    "li button[aria-keyshortcuts]",
  );
  const next = buttons?.[Math.min(place, buttons.length - 1)];
  (next ?? main?.querySelector("h1"))?.focus();
}

/**
 * Which thought is being sorted or deleted, and where the keyboard goes
 * afterwards: the row that took its place, or the heading when none is left.
 */
export function useSorting() {
  const main = useRef<HTMLElement>(null);
  const [thought, setThought] = useState<Thought | null>(null);
  const [doomed, setDoomed] = useState<Thought | null>(null);
  const [moved, setMoved] = useState("");
  const sortedAt = useRef<number | null>(null);

  useEffect(() => {
    const place = sortedAt.current;
    if (thought !== null || doomed !== null || place === null) {
      return;
    }
    sortedAt.current = null;
    focusPlace(main.current, place);
  }, [thought, doomed]);

  return {
    main,
    thought,
    moved,
    doomed,
    ask: (chosen: Thought) => {
      setMoved("");
      setDoomed(chosen);
    },
    keep: () => {
      setDoomed(null);
    },
    open: (chosen: Thought) => {
      setMoved("");
      setThought(chosen);
    },
    goneFrom: (place: number, words: string) => {
      sortedAt.current = place;
      setMoved(words);
    },
    close: () => {
      setThought(null);
    },
  };
}
