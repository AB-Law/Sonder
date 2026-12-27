/** A note's topics (collections) and labels (tags), and changing them. */
import { useCallback, useState } from "react";

import {
  groupNamed,
  groupsOfNote,
  setMember,
  type Group,
  type GroupKind,
} from "../../shared/groupApi";
import { useLoad } from "../../shared/useLoad";

export type NoteGroups = Record<GroupKind, Group[]>;

async function read(noteId: string): Promise<NoteGroups | null> {
  const [collections, tags] = await Promise.all([
    groupsOfNote("collections", noteId),
    groupsOfNote("tags", noteId),
  ]);
  return collections && tags ? { collections, tags } : null;
}

export function useNoteGroups(noteId: string) {
  const load = useCallback(() => read(noteId), [noteId]);
  const { state, retry, replace } = useLoad(load);
  const [problem, setProblem] = useState("");

  /** Does one change, then shows what the server now has. */
  async function change(words: string, send: () => Promise<boolean>) {
    setProblem("");
    const done = await send();
    const now = done ? await read(noteId) : null;
    if (now) {
      replace(now);
    } else {
      setProblem(words);
    }
    return now !== null;
  }

  const add = (kind: GroupKind, name: string) =>
    change(`“${name}” was not added. Try again.`, async () => {
      const group = await groupNamed(kind, name);
      return group !== null && setMember(kind, group.id, noteId, true);
    });

  const remove = (kind: GroupKind, group: Group) =>
    change(`“${group.name}” was not removed. Try again.`, () =>
      setMember(kind, group.id, noteId, false),
    );

  return { state, retry, problem, add, remove };
}
