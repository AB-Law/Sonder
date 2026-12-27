/** The calls for one note's type and field values. */
import {
  noteTypesProperties,
  noteTypesSetType,
  noteTypesSetValues,
  type NoteProperties,
} from "../../api/client";

export type Value = string | number | null;

export async function readProperties(
  noteId: string,
): Promise<NoteProperties | null> {
  const { data } = await noteTypesProperties({ path: { note_id: noteId } });
  return data ?? null;
}

export async function saveType(
  noteId: string,
  typeId: string | null,
): Promise<NoteProperties | null> {
  const { data } = await noteTypesSetType({
    path: { note_id: noteId },
    body: { type_id: typeId },
  });
  return data ?? null;
}

export async function saveValue(
  noteId: string,
  fieldId: string,
  value: Value,
): Promise<NoteProperties | null> {
  const { data } = await noteTypesSetValues({
    path: { note_id: noteId },
    body: { values: { [fieldId]: value } },
  });
  return data ?? null;
}
