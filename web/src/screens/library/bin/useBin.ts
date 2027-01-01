import { useState } from "react";

import type { BinnedSummary } from "../../../api/client";
import { useLoad } from "../../../shared/useLoad";
import { destroy, readBin, restore } from "./binApi";

/** What was just done, with the note to open if it is back. */
export interface Done {
  words: string;
  noteId?: string;
}

function restored(name: string, noteId: string, dayTaken: boolean): Done {
  const words = dayTaken
    ? `${name} is back as an ordinary note, as that day has another page now. It stays private.`
    : `${name} is back.`;
  return { words, noteId };
}

/** The bin, and the two ways out of it. */
export function useBin() {
  const { state, retry, replace } = useLoad(readBin);
  const [done, setDone] = useState<Done | null>(null);

  function leave(noteId: string, said: Done) {
    if (state.kind === "ready") {
      const notes = state.value.notes.filter(({ id }) => id !== noteId);
      replace({ ...state.value, notes });
    }
    setDone(said);
  }

  return {
    state,
    retry,
    done,
    restore: async (note: BinnedSummary, name: string) => {
      setDone(null);
      const came = await restore(note.id);
      if ("problem" in came) {
        setDone({ words: came.problem });
        return;
      }
      leave(note.id, restored(name, note.id, came.dayTaken));
    },
    destroy: async (note: BinnedSummary, name: string) => {
      const problem = await destroy(note.id);
      if (!problem) {
        leave(note.id, { words: `${name} is deleted for good.` });
      }
      return problem;
    },
  };
}
