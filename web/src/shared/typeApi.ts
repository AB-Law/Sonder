/** The note types, which both the Library and a note's details list. */
import { noteTypesAllTypes, type NoteType } from "../api/client";

export async function allTypes(): Promise<NoteType[] | null> {
  return (await noteTypesAllTypes()).data ?? null;
}
