/** The calls for one space: reading it with its blocks, and arranging them. */
import {
  spacesArrange,
  spacesOne,
  spacesOverview,
  type NoteType,
  type OverviewBlock,
  type Space,
} from "../../../api/client";
import { savesDone } from "../../../shared/pendingSaves";
import { allTypes } from "../../../shared/typeApi";

export interface Overview {
  space: Space;
  blocks: OverviewBlock[];
  /** Every note type, which is what a block can list. */
  types: NoteType[];
}

/** "missing" when there is no such space, and null if it could not be read. */
export async function readOverview(
  id: string,
): Promise<Overview | "missing" | null> {
  await savesDone();
  const path = { space_id: id };
  const [space, blocks, types] = await Promise.all([
    spacesOne({ path }),
    spacesOverview({ path }),
    allTypes(),
  ]);
  if (space.response?.status === 404) {
    return "missing";
  }
  return space.data && blocks.data && types
    ? { space: space.data, blocks: blocks.data, types }
    : null;
}

/** Sends every block in order, so sending it twice changes nothing. */
export async function saveBlocks(
  id: string,
  typeIds: string[],
): Promise<boolean> {
  const blocks = typeIds.map((type) => ({ note_type_id: type }));
  const path = { space_id: id };
  return (await spacesArrange({ path, body: { blocks } })).data !== undefined;
}
