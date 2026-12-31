/** Draft, canon and discarded: their words, and the calls for a note's. */
import {
  spacesSetStatus,
  spacesStatusesOfNote,
  type LabelledStatus,
  type NoteStatus,
} from "../api/client";

export type { LabelledStatus, NoteStatus };

export const STATUSES: Record<NoteStatus, { word: string; meaning: string }> = {
  draft: { word: "Draft", meaning: "Still being tried out." },
  canon: { word: "Canon", meaning: "Settled. This is how it is." },
  discarded: { word: "Discarded", meaning: "Set aside and kept." },
};

export const STATUS_ORDER: NoteStatus[] = ["draft", "canon", "discarded"];

export function isStatus(value: string): value is NoteStatus {
  return value in STATUSES;
}

/** Only the spaces with labels on. Null if they could not be read. */
export async function labelledStatuses(
  noteId: string,
): Promise<LabelledStatus[] | null> {
  return (
    (await spacesStatusesOfNote({ path: { note_id: noteId } })).data ?? null
  );
}

const CHOSEN = "sonder:status-chosen";

/** Tells other parts of a screen that a status was chosen in the status row. */
export function announceStatusChosen(): void {
  window.dispatchEvent(new Event(CHOSEN));
}

/** Answers the way to stop listening. */
export function onStatusChosen(listener: () => void): () => void {
  window.addEventListener(CHOSEN, listener);
  return () => {
    window.removeEventListener(CHOSEN, listener);
  };
}

export async function saveStatus(
  spaceId: string,
  noteId: string,
  status: NoteStatus,
): Promise<boolean> {
  const path = { space_id: spaceId, note_id: noteId };
  return (
    (await spacesSetStatus({ path, body: { status } })).response?.ok === true
  );
}
