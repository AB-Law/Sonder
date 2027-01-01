/** Making types and fields, with a refusal turned into words. */
import {
  noteTypesAddField,
  noteTypesCreate,
  noteTypesDelete,
  noteTypesRename,
  type FieldDefinition,
  type NoteType,
} from "../../api/client";

export type Made = { type: NoteType } | { problem: string };

function outcome(
  data: NoteType | undefined,
  response: Response | undefined,
  taken: string,
): Made {
  if (data) {
    return { type: data };
  }
  return {
    problem:
      response?.status === 409 ? taken : "That was not saved. Try again.",
  };
}

export async function createType(name: string): Promise<Made> {
  const { data, response } = await noteTypesCreate({
    body: { type_id: crypto.randomUUID(), name },
  });
  return outcome(data, response, "You already have a type with this name.");
}

export async function renameType(typeId: string, name: string): Promise<Made> {
  const { data, response } = await noteTypesRename({
    path: { type_id: typeId },
    body: { name },
  });
  return outcome(data, response, "You already have a type with this name.");
}

/** "" when the type is gone, which it may have been already. */
export async function deleteType(typeId: string): Promise<string> {
  const { response } = await noteTypesDelete({ path: { type_id: typeId } });
  return response?.ok || response?.status === 404
    ? ""
    : "That was not deleted. Try again.";
}

export async function addField(
  typeId: string,
  field: FieldDefinition,
): Promise<Made> {
  const { data, response } = await noteTypesAddField({
    path: { type_id: typeId },
    body: field,
  });
  return outcome(data, response, "This type already has a field of this name.");
}
