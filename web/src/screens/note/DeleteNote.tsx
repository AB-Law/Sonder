/** "Delete note" at the foot of Details, and the question before it happens. */
import { useState } from "react";

import { notesRemove } from "../../api/client";
import { FormDialog } from "../../shared/FormDialog";
import { forgetNote } from "../../shared/lastNote";
import { openHome } from "../../shared/noteAddress";
import { learnNames } from "./linkNames";
import { discardNote } from "./savers";

/** Answers what went wrong, or "" once the note is gone. */
async function deleteNote(noteId: string): Promise<string> {
  const { response } = await notesRemove({ path: { note_id: noteId } });
  if (response?.ok !== true) {
    return "The note was not deleted. Check that Sonder is running, then try again.";
  }
  discardNote(noteId);
  forgetNote(noteId);
  learnNames([[noteId, null]]);
  openHome();
  return "";
}

export function DeleteNote({ noteId }: { noteId: string }) {
  const [asking, setAsking] = useState(false);
  return (
    <>
      <button
        type="button"
        className="note-tool details-delete"
        onClick={() => {
          setAsking(true);
        }}
      >
        Delete note
      </button>
      {asking && (
        <FormDialog
          title="Delete this note for good?"
          note="This cannot be undone."
          action="Delete for good"
          onSave={() => deleteNote(noteId)}
          onClose={() => {
            setAsking(false);
          }}
        >
          <p>
            Its text, earlier versions, links and pictures are removed. Other
            notes that link to it keep the name they used. Backups and exports
            you made earlier still have it.
          </p>
        </FormDialog>
      )}
    </>
  );
}
