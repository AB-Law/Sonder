/** The calls the @ picker makes. */
import { notesCreate, notesFindByName } from "../../api/client";

export interface Target {
  noteId: string;
  name: string;
  /** The note's type, such as Book. */
  kind: string;
}

const SHOWN = 8;

/** Notes whose name holds the words, or null if they could not be read. */
export async function findTargets(
  words: string,
  except: string,
): Promise<Target[] | null> {
  // One more than is shown, in case the open note is among them.
  const { data } = await notesFindByName({
    body: { name: words, limit: SHOWN + 1 },
  });
  if (!data) {
    return null;
  }
  return data.notes
    .filter((note) => note.id !== except && note.name !== "")
    .slice(0, SHOWN)
    .map((note) => ({
      noteId: note.id,
      name: note.name,
      kind: note.type_name ?? "Note",
    }));
}

/** A new note holding only its title, or null if it could not be stored. */
export async function createTarget(name: string): Promise<string | null> {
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
  return data ? noteId : null;
}

function emptyLine() {
  return { type: "paragraph", attrs: { id: crypto.randomUUID() } };
}
