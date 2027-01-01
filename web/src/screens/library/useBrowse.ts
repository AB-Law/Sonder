/** What the Library can be narrowed by, and the notes that match, in pages. */
import { useCallback, useState } from "react";

import {
  notesListing,
  spacesSummaries,
  type NotePage,
  type NoteType,
  type SpaceSummary,
} from "../../api/client";
import { allGroups, type Group } from "../../shared/groupApi";
import type { Chosen } from "../../shared/libraryAddress";
import { savesDone } from "../../shared/pendingSaves";
import { allTypes } from "../../shared/typeApi";
import { useLoad } from "../../shared/useLoad";

export interface Choices {
  collections: Group[];
  labels: Group[];
  types: NoteType[];
  spaces: SpaceSummary[];
}

async function readChoices(): Promise<Choices | null> {
  const [collections, labels, types, spaces] = await Promise.all([
    allGroups("collections"),
    allGroups("tags"),
    allTypes(),
    spacesSummaries(),
  ]);
  return collections && labels && types && spaces.data
    ? { collections, labels, types, spaces: spaces.data }
    : null;
}

export function useChoices() {
  return useLoad(readChoices);
}

async function readPage(
  { collection, label, type, space, order }: Chosen,
  after: string | null,
): Promise<NotePage | null> {
  await savesDone();
  const query = { collection, label, type, space, order, after };
  return (await notesListing({ query })).data ?? null;
}

export type More = "idle" | "loading" | "failed";

/**
 * The first page, and the ones asked for after it. Whoever uses this must be
 * made anew when what is chosen changes, so a late page cannot join another
 * list.
 */
export function useNotePages(chosen: Chosen) {
  const [asked] = useState(chosen);
  const load = useCallback(() => readPage(asked, null), [asked]);
  const { state, retry, replace } = useLoad(load);
  const [more, setMore] = useState<More>("idle");
  // Where the newest page starts, so the keyboard can carry on from there.
  const [added, setAdded] = useState<number | null>(null);

  async function showMore() {
    if (state.kind !== "ready" || more === "loading") {
      return;
    }
    const { notes, next } = state.value;
    setMore("loading");
    const page = await readPage(asked, next);
    setMore(page ? "idle" : "failed");
    if (page) {
      replace({ notes: [...notes, ...page.notes], next: page.next });
      setAdded(notes.length);
    }
  }

  return { state, retry, more, added, showMore };
}
