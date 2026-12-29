/** A new note of one type, made straight into a space. */
import {
  noteTypesSetType,
  notesCreate,
  spacesAddNote,
  type NewNote,
} from "../../../api/client";

/** An empty title and line. Its IDs are kept, so sending it twice is safe. */
export function draftNote(): NewNote {
  const id = () => crypto.randomUUID();
  return {
    note_id: id(),
    version_id: id(),
    content: {
      type: "doc",
      content: [
        { type: "heading", attrs: { id: id(), level: 1 } },
        { type: "paragraph", attrs: { id: id() } },
      ],
    },
  };
}

/** False if any step was not stored. Sending the same draft again finishes it. */
export async function storeInSpace(
  spaceId: string,
  typeId: string,
  draft: NewNote,
): Promise<boolean> {
  const path = { note_id: draft.note_id };
  if (!(await notesCreate({ body: draft })).data) {
    return false;
  }
  if (!(await noteTypesSetType({ path, body: { type_id: typeId } })).data) {
    return false;
  }
  const added = await spacesAddNote({ path: { ...path, space_id: spaceId } });
  return added.response?.ok === true;
}
