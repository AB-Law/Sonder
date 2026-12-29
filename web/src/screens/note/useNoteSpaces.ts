/** The spaces there are, the ones this note is in, and changing that. */
import { useCallback, useState } from "react";

import {
  addToSpace,
  allSpaces,
  removeFromSpace,
  spacesWithNote,
  type Filed,
  type Space,
} from "../../shared/spaceApi";
import { announceSpacesChanged } from "../../shared/spacesChanged";
import { useLoad } from "../../shared/useLoad";

export interface NoteSpacesState {
  all: Space[];
  joined: Space[];
}

const PROBLEMS: Record<Exclude<Filed, "done">, string> = {
  linked: "This note is linked to other notes. Remove those links first.",
  failed: "That was not saved. Try again.",
};

export function useNoteSpaces(noteId: string) {
  const load = useCallback(async (): Promise<NoteSpacesState | null> => {
    const [all, joined] = await Promise.all([
      allSpaces(),
      spacesWithNote(noteId),
    ]);
    return all && joined ? { all, joined } : null;
  }, [noteId]);
  const { state, retry, replace } = useLoad(load);
  const [message, setMessage] = useState({ words: "", failed: false });

  async function apply(sent: Promise<Filed>, joined: Space[]) {
    setMessage({ words: "Saving…", failed: false });
    const result = await sent;
    if (result === "done" && state.kind === "ready") {
      replace({ all: state.value.all, joined });
      announceSpacesChanged();
      setMessage({ words: "Saved", failed: false });
      return "";
    }
    const words = PROBLEMS[result === "done" ? "failed" : result];
    setMessage({ words, failed: true });
    return words;
  }

  const current = state.kind === "ready" ? state.value.joined : [];
  return {
    state,
    retry,
    message,
    /** Answers what went wrong, or "". */
    add: (space: Space) =>
      apply(addToSpace(space.id, noteId, false), [...current, space]),
    move: (space: Space) => apply(addToSpace(space.id, noteId, true), [space]),
    remove: (space: Space) =>
      apply(
        removeFromSpace(space.id, noteId),
        current.filter((each) => each.id !== space.id),
      ),
  };
}
