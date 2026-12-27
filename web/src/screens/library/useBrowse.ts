/** The collections and labels there are, and the notes in the chosen ones. */
import { useCallback } from "react";

import {
  allGroups,
  notesIn,
  type Group,
  type GroupedNote,
} from "../../shared/groupApi";
import type { Chosen } from "../../shared/libraryAddress";
import { useLoad } from "../../shared/useLoad";

export interface Groups {
  collections: Group[];
  labels: Group[];
}

async function readGroups(): Promise<Groups | null> {
  const [collections, labels] = await Promise.all([
    allGroups("collections"),
    allGroups("tags"),
  ]);
  return collections && labels ? { collections, labels } : null;
}

export function useGroups() {
  return useLoad(readGroups);
}

/** With both chosen, only the notes that are in both. */
export function useChosenNotes({ collection, label }: Chosen) {
  const load = useCallback(async (): Promise<GroupedNote[] | null> => {
    const lists = await Promise.all([
      ...(collection ? [notesIn("collections", collection)] : []),
      ...(label ? [notesIn("tags", label)] : []),
    ]);
    if (lists.some((list) => list === null)) {
      return null;
    }
    const [first = [], second] = lists.flatMap((list) => (list ? [list] : []));
    if (!second) {
      return first;
    }
    const both = new Set(second.map((note) => note.id));
    return first.filter((note) => both.has(note.id));
  }, [collection, label]);
  return useLoad(load);
}
