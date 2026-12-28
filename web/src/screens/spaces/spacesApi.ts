/** The calls for the list of spaces: reading it, and making a space. */
import {
  spacesAllSpaces,
  spacesCreate,
  spacesNotes,
  type NewSpace,
  type Space,
} from "../../api/client";

export interface ListedSpace {
  space: Space;
  notes: number;
}

async function listed(space: Space): Promise<ListedSpace | null> {
  const { data } = await spacesNotes({ path: { space_id: space.id } });
  return data ? { space, notes: data.length } : null;
}

/** Every space with how many notes it has, oldest first. Null if unread. */
export async function listSpaces(): Promise<ListedSpace[] | null> {
  const { data } = await spacesAllSpaces();
  if (!data) {
    return null;
  }
  const spaces = await Promise.all(data.map(listed));
  const read = spaces.filter((space) => space !== null);
  return read.length === spaces.length ? read : null;
}

/** A resend with the same ID makes the space once. Null if it was not made. */
export async function createSpace(body: NewSpace): Promise<Space | null> {
  return (await spacesCreate({ body })).data ?? null;
}
