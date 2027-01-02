/**
 * "Delete note", or "Delete page" for a journal page, at the foot of Details,
 * and the question before it happens.
 */
import { useState } from "react";

import { binPut } from "../../api/client";
import { FormDialog } from "../../shared/FormDialog";
import { openHome } from "../../shared/noteAddress";
import { learnNames } from "./linkNames";
import { discardNote, finishNote } from "./savers";

/** Answers what went wrong, or "" once the note is gone. */
async function deleteNote(noteId: string, what: string): Promise<string> {
  await finishNote(noteId);
  const { response } = await binPut({ path: { note_id: noteId } });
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
      title: "Delete this note?",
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
          note="You can restore it from the bin, in the Library, for 30 days."
          action="Move to bin"
          onSave={() => deleteNote(noteId, what)}
          onClose={() => {
            setAsking(false);
          }}
        >
          <p>It leaves your notes, links, search and what AI reads. {after}</p>
        </FormDialog>
      )}
    </>
  );
}
