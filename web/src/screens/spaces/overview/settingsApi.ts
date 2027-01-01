/** The calls Space settings makes. */
import {
  noteTypesCreate,
  spacesDescribe,
  spacesKeepSeparate,
  spacesRemove,
  spacesRename,
  spacesSwitch,
  type SharedNote,
  type SharedNotes,
  type SplitChoice,
  type Switches,
} from "../../../api/client";
import { allTypes } from "../../../shared/typeApi";

export async function renameSpace(id: string, name: string): Promise<boolean> {
  const sent = await spacesRename({ path: { space_id: id }, body: { name } });
  return sent.data !== undefined;
}

export async function describeSpace(
  id: string,
  description: string,
): Promise<boolean> {
  const path = { space_id: id };
  const sent = await spacesDescribe({ path, body: { description } });
  return sent.data !== undefined;
}

/** The ID of the note type of this name, made if there is none. */
export async function kindId(name: string): Promise<string | null> {
  const wanted = name.toLowerCase();
  const found = (await allTypes())?.find(
    (type) => type.name.toLowerCase() === wanted,
  );
  if (found) {
    return found.id;
  }
  const body = { type_id: crypto.randomUUID(), name };
  return (await noteTypesCreate({ body })).data?.id ?? null;
}

export async function setSwitches(
  id: string,
  switches: Required<Switches>,
): Promise<boolean> {
  const path = { space_id: id };
  return (await spacesSwitch({ path, body: switches })).data !== undefined;
}

function isShared(error: unknown): error is SharedNotes {
  return typeof error === "object" && error !== null && "shared" in error;
}

/**
 * Keeps the space separate, first doing what was chosen for shared notes.
 * Answers the notes still shared, none if it is now separate, or null if unsent.
 * While any are shared, nothing has changed.
 */
export async function keepSeparate(
  id: string,
  choices: Record<string, SplitChoice> = {},
): Promise<SharedNote[] | null> {
  const sent = await spacesKeepSeparate({
    path: { space_id: id },
    body: { choices },
  });
  if (sent.data) {
    return [];
  }
  const error: unknown = sent.error;
  return sent.response?.status === 409 && isShared(error) ? error.shared : null;
}

/** Answers what stopped it, or "" when the space is gone. */
export async function removeSpace(id: string): Promise<string> {
  const { response } = await spacesRemove({ path: { space_id: id } });
  // A space that is already gone was removed, perhaps by an unanswered try.
  if (response?.ok || response?.status === 404) {
    return "";
  }
  return response?.status === 409
    ? "Take the notes out of this separate space before removing it."
    : "The space was not removed. Try again.";
}
