/** Adding or changing one entry of the schedule. */
import { useState } from "react";

import { CONTROL } from "../../shared/controlStyles";
import { FormDialog } from "../../shared/FormDialog";
import { EntryFields } from "./EntryFields";
import type { Calendar } from "./useCalendar";
import type { Draft } from "./useEntryForm";

interface Props {
  draft: Draft;
  calendar: Calendar;
  onClose: () => void;
}

/** What is wrong with it, or "" when it can be sent. */
function problem(draft: Draft): string {
  if (!draft.title.trim()) {
    return "Give it a title.";
  }
  if (!draft.day) {
    return "Choose a day.";
  }
  if (!draft.allDay && !(draft.starts && draft.ends > draft.starts)) {
    return "It must end after it starts.";
  }
  return "";
}

export function EntryDialog({ draft: opened, calendar, onClose }: Props) {
  const [draft, setDraft] = useState(opened);
  const [removeFailed, setRemoveFailed] = useState(false);

  async function save(): Promise<string> {
    const wrong = problem(draft);
    if (wrong) {
      return wrong;
    }
    const { day, title, allDay, starts, ends } = draft;
    const times = allDay ? {} : { starts, ends };
    const stored = await calendar.save(draft.id, { day, title, ...times });
    return stored ? "" : "Not saved. Sonder is not answering. Try again.";
  }

  async function remove() {
    const removed = await calendar.remove(draft.id);
    setRemoveFailed(!removed);
    if (removed) {
      onClose();
    }
  }

  return (
    <FormDialog
      title={draft.stored ? "Change entry" : "New entry"}
      note="Only you see this. No AI reads it."
      action="Save"
      onSave={save}
      onClose={onClose}
    >
      <EntryFields draft={draft} control={CONTROL} onChange={setDraft} />
      {draft.stored && (
        <button
          type="button"
          className="justify-self-start text-sm font-medium text-danger underline"
          onClick={() => void remove()}
        >
          Delete entry
        </button>
      )}
      {removeFailed && (
        <p role="alert" className="text-sm font-medium text-danger">
          Not deleted. Try again.
        </p>
      )}
    </FormDialog>
  );
}
