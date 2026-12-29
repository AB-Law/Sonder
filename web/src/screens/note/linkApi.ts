/** The calls the @ picker makes. */
import {
  notesCreate,
  notesFindByName,
  type ListedNote,
} from "../../api/client";
import { addToSpace } from "../../shared/spaceApi";

export interface Target {
  noteId: string;
  name: string;
  /** The note's type, such as Book. */
  kind: string;
  /** A real life note, seen from a separate space: only "based on" reaches it. */
  realLife?: true;
}

export interface Found {
  notes: Target[];
  /** The separate space linked from, or null in real life. */
  spaceId: string | null;
}

const SHOWN = 8;
const REAL_SHOWN = 4;

function targets(notes: ListedNote[], except: string, most: number): Target[] {
  return notes
    .filter((note) => note.id !== except && note.name !== "")
    .slice(0, most)
    .map((note) => ({
      noteId: note.id,
      name: note.name,
      kind: note.type_name ?? "Note",
    }));
}

/**
 * Notes of the open note's world whose name holds the words, then any real life
 * ones it can be based on. Null if they could not be read.
 */
export async function findTargets(
  words: string,
  from: string,
): Promise<Found | null> {
  // One more than is shown, in case the open note is among them.
  const { data } = await notesFindByName({
    body: { name: words, limit: SHOWN + 1, from_note_id: from },
  });
  if (!data) {
    return null;
  }
  const real = targets(data.real_life ?? [], from, REAL_SHOWN);
  return {
    notes: [
      ...targets(data.notes, from, SHOWN),
      ...real.map((target) => ({ ...target, realLife: true as const })),
    ],
    spaceId: data.world_id ?? null,
  };
}

/**
 * A new note holding only its title, or null if it could not be stored. It is
 * put in `spaceId`, a separate space, so that it is in the linking note's world.
 */
export async function createTarget(
  name: string,
  spaceId: string | null,
): Promise<string | null> {
  const noteId = crypto.randomUUID();
  const title = {
    type: "heading",
    attrs: { id: crypto.randomUUID(), level: 1 },
    content: [{ type: "text", text: name }],
  };
  const { data } = await notesCreate({
    body: {
      note_id: noteId,
      version_id: crypto.randomUUID(),
      content: { type: "doc", content: [title, emptyLine()] },
    },
  });
  if (!data) {
    return null;
  }
  if (spaceId && (await addToSpace(spaceId, noteId, false)) !== "done") {
    return null;
  }
  return noteId;
}

function emptyLine() {
  return { type: "paragraph", attrs: { id: crypto.randomUUID() } };
}
