/** Search by name: moves to a drawn match, or to the page that draws one. */
import { useEffect, useRef, useState, type RefObject } from "react";

import { drawnMatches } from "./filters";
import type { Graph } from "./model";

/** A note found by name that is not drawn, and the page that draws it. */
export interface Found {
  note_id: string;
  after: number;
}

/** Null when no note has the name, and "failed" when nothing answered. */
export type Search<F extends Found = Found> = (
  words: string,
) => Promise<F | null | "failed">;

interface Asked<F extends Found> {
  graph: Graph;
  /** The graph as read, which may say where to start. */
  read: Graph;
  /** Looks among the notes that are not drawn. */
  search: Search<F>;
  /** Holds the buttons of the drawing or the list. */
  body: RefObject<HTMLElement | null>;
  onPage: (after: number, found: F) => void;
}

/** Focuses a note's button, now or once the page that draws it is read. */
function useMoveTo(
  graph: Graph,
  read: Graph,
  body: RefObject<HTMLElement | null>,
) {
  // Found on a page that is not drawn yet.
  const wanted = useRef<string | null>(null);
  const [moving] = useState(() => ({
    to: (noteId: string) => {
      body.current
        ?.querySelector<HTMLElement>(`[data-note="${noteId}"]`)
        ?.focus();
    },
    later: (noteId: string | null) => {
      wanted.current = noteId;
    },
  }));

  useEffect(() => {
    const id = wanted.current;
    if (id && graph.notes.some((note) => note.id === id)) {
      wanted.current = null;
      moving.to(id);
    }
  });

  // A graph may say where to start, as after a group is opened or closed.
  useEffect(() => {
    if (read.focus) {
      moving.to(read.focus);
    }
  }, [read, moving]);
  return moving;
}

export function useFind<F extends Found>({
  graph,
  read,
  search,
  body,
  onPage,
}: Asked<F>) {
  const [said, setSaid] = useState("");
  // Enter again with the same words goes on to the next match.
  const last = useRef({ words: "", at: -1 });
  const move = useMoveTo(graph, read, body);
  // Only the newest search may move the graph.
  const asking = useRef(0);

  async function find(words: string) {
    const ask = (asking.current += 1);
    move.later(null);
    setSaid("");
    if (words.trim() === "") {
      return;
    }
    const matches = drawnMatches(graph, words);
    const at = last.current.words === words ? last.current.at + 1 : 0;
    last.current = { words, at };
    const next = matches[at % matches.length];
    if (next !== undefined) {
      move.to(next);
      return;
    }
    const found = await search(words);
    if (ask !== asking.current) {
      return;
    }
    if (found === "failed") {
      setSaid("The search did not answer. Try again.");
    } else if (found === null) {
      setSaid("Nothing here matches.");
    } else {
      move.later(found.note_id);
      onPage(found.after, found);
    }
  }

  return {
    said,
    find: (words: string) => void find(words),
    forget: () => {
      asking.current += 1;
      move.later(null);
      setSaid("");
    },
  };
}
