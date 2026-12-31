/**
 * "Delete note", or "Delete page" for a journal page, at the foot of Details,
 * and the question before it happens.
 */
import { useState } from "react";

import { notesRemove } from "../../api/client";
import { FormDialog } from "../../shared/FormDialog";
import { openHome } from "../../shared/noteAddress";
import { learnNames } from "./linkNames";
import { discardNote } from "./savers";

/** Answers what went wrong, or "" once the note is gone. */
async function deleteNote(noteId: string, what: string): Promise<string> {
  const { response } = await notesRemove({ path: { note_id: noteId } });
  if (response?.ok !== true) {
    return `The ${what} was not deleted. Check that Sonder is running, then try again.`;
  }
  discardNote(noteId);
  learnNames([[noteId, null]]);
  openHome();
  return "";
}

interface Props {
  noteId: string;
  /** For a journal page, its date in words. */
  day?: string | undefined;
}

function words(day: string | undefined) {
  if (day === undefined) {
    return {
      what: "note",
      button: "Delete note",
      title: "Delete this note for good?",
      after: "Other notes that link to it keep the name they used.",
    };
  }
  return {
    what: "page",
    button: "Delete page",
    title: `Delete the journal page of ${day}?`,
    after: "Opening that day again gives an empty page.",
  };
}

export function DeleteNote({ noteId, day }: Props) {
  const [asking, setAsking] = useState(false);
  const { what, button, title, after } = words(day);
  return (
    <>
      <button
        type="button"
        className="note-tool details-delete"
        onClick={() => {
          setAsking(true);
        }}
      >
        {button}
      </button>
      {asking && (
        <FormDialog
          title={title}
          note="This cannot be undone."
          action="Delete for good"
          onSave={() => deleteNote(noteId, what)}
          onClose={() => {
            setAsking(false);
          }}
        >
          <p>
            Its text, earlier versions, links and pictures are removed. {after}{" "}
            Backups and exports you made earlier still have it.
          </p>
        </FormDialog>
      )}
    </>
  );
}
