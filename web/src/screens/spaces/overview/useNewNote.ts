/** "+ New" under a block: stores the note, then opens it to be written. */
import { useRef, useState } from "react";

import type { NewNote } from "../../../api/client";
import { goTo, notePath } from "../../../shared/noteAddress";
import { draftNote, storeInSpace } from "./newNoteApi";

export function useNewNote(spaceId: string) {
  // Kept until stored, so a second try finishes the same note.
  const drafts = useRef(new Map<string, NewNote>());
  const busy = useRef(false);
  const [failed, setFailed] = useState(false);

  async function make(typeId: string): Promise<void> {
    if (busy.current) {
      return;
    }
    busy.current = true;
    setFailed(false);
    const draft = drafts.current.get(typeId) ?? draftNote();
    drafts.current.set(typeId, draft);
    const stored = await storeInSpace(spaceId, typeId, draft);
    busy.current = false;
    if (!stored) {
      setFailed(true);
      return;
    }
    drafts.current.delete(typeId);
    // "fresh" puts the keyboard at the title.
    goTo(notePath(draft.note_id), "fresh");
  }

  return { failed, make };
}
