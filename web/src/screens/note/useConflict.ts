/** Asks whether two versions of the note are waiting for a choice. */
import { useEffect, useState } from "react";

import { notesWaiting } from "../../api/client";

/** "unknown" until the app answers. */
export type ConflictState = "unknown" | "waiting" | "none";

/** `told` is set when a save here met another text: the answer may be new. */
export function useConflict(noteId: string, told: boolean): ConflictState {
  const [conflict, setConflict] = useState<ConflictState>("unknown");

  useEffect(() => {
    let wanted = true;
    void notesWaiting({ path: { note_id: noteId } }).then(({ data }) => {
      if (wanted && data !== undefined) {
        setConflict(data === null ? "none" : "waiting");
      }
    });
    return () => {
      wanted = false;
    };
  }, [noteId, told]);

  return conflict;
}
