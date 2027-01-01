/** The calls for the list of spaces: reading it, and making a space. */
import {
  spacesCreate,
  spacesSummaries,
  type NewSpace,
  type Space,
  type SpaceSummary,
} from "../../api/client";

export type ListedSpace = SpaceSummary;

/** Every space with what is in it, oldest first. Null if unread. */
export async function listSpaces(): Promise<ListedSpace[] | null> {
  return (await spacesSummaries()).data ?? null;
}

/** A resend with the same ID makes the space once. Null if it was not made. */
export async function createSpace(body: NewSpace): Promise<Space | null> {
  return (await spacesCreate({ body })).data ?? null;
}
