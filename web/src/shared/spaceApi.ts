/** The calls for which spaces a note is in. */
import {
  spacesAddNote,
  spacesAllSpaces,
  spacesOfNote,
  spacesRemoveNote,
  type Space,
} from "../api/client";

export type { Space };

/** What happened. "linked" means links would cross into or out of a world. */
export type Filed = "done" | "linked" | "failed";

function filed(response: Response | undefined): Filed {
  if (response?.ok) {
    return "done";
  }
  return response?.status === 409 ? "linked" : "failed";
}

export async function allSpaces(): Promise<Space[] | null> {
  return (await spacesAllSpaces()).data ?? null;
}

export async function spacesWithNote(noteId: string): Promise<Space[] | null> {
  return (await spacesOfNote({ path: { note_id: noteId } })).data ?? null;
}

/** With `move`, a separate space takes the note out of its other spaces. */
export async function addToSpace(
  spaceId: string,
  noteId: string,
  move: boolean,
): Promise<Filed> {
  const path = { space_id: spaceId, note_id: noteId };
  return filed((await spacesAddNote({ path, query: { move } })).response);
}

export async function removeFromSpace(
  spaceId: string,
  noteId: string,
): Promise<Filed> {
  const path = { space_id: spaceId, note_id: noteId };
  return filed((await spacesRemoveNote({ path })).response);
}

export function spaceChoiceName(space: Space): string {
  return space.kept_separate ? `${space.name} (kept separate)` : space.name;
}
