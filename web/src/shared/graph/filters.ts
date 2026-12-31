/** Narrowing and searching a graph, for every graph view. See README.md. */
import type { Origin } from "../../api/client";
import type { Graph } from "./model";

/** Each is empty for "all". */
export interface Filters {
  /** A type's ID, or "journal", "inbox" or "note" (no type). */
  type: string;
  /** A tag's ID. */
  tag: string;
  /** Yours or AI's links. */
  by: "" | Origin;
}

export interface Choice {
  value: string;
  label: string;
}

/** What the lists in the filters offer, "all" aside. */
export interface Choices {
  types: Choice[];
  tags: Choice[];
}

export const NO_FILTERS: Filters = { type: "", tag: "", by: "" };

export const LINK_CHOICES: (Choice & { value: Origin })[] = [
  { value: "you", label: "Mine" },
  { value: "ai", label: "AI’s" },
];

export function countOf({ type, tag, by }: Filters): number {
  return [type, tag, by].filter(Boolean).length;
}

/** What the server is asked for: only the filters that are set. */
export function asQuery({ type, tag, by }: Filters) {
  return {
    ...(type && { type }),
    ...(tag && { tag }),
    ...(by && { by }),
  };
}

/** The types to choose from: yours, and the kinds that are not types. */
export function typeChoices(types: { id: string; name: string }[]): Choice[] {
  return [
    ...types.map(({ id, name }) => ({ value: id, label: name })),
    { value: "journal", label: "Journal" },
    { value: "inbox", label: "Inbox" },
    { value: "note", label: "No type" },
  ];
}

const plain = (words: string) =>
  words.normalize("NFC").replace(/\s+/g, " ").trim().toLowerCase();

/** The drawn notes with these letters in their name, best first. */
export function drawnMatches(graph: Graph, words: string): string[] {
  const needle = plain(words);
  return needle
    ? graph.notes
        .filter((note) => plain(note.name).includes(needle))
        .map((note) => note.id)
    : [];
}
