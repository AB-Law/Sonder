/** Reads a space's graph, and the types that mark its dots. */
import {
  graphFindInSpaceGraph,
  graphSpaceGraph,
  spacesOne,
  type Space,
  type SpaceGraph,
  type SpaceMatch,
} from "../../../api/client";
import { asQuery, type Filters } from "../../../shared/graph/filters";
import type { Graph } from "../../../shared/graph/model";
import {
  linkOf,
  readMarking,
  type Marking,
} from "../../../shared/graph/reading";
import { savesDone } from "../../../shared/pendingSaves";

export interface Mapped extends Marking {
  space: Space;
  graph: Graph;
  /** Notes the filters leave, drawn or not. */
  total: number;
  /** Where the next ones start, or null when there are none. */
  next: number | null;
}

function graphOf({ notes, links }: SpaceGraph): Graph {
  return {
    notes: notes.map((note) => ({
      id: note.id,
      name: note.name,
      type: note.type_name,
      // No note is in the middle.
      steps: 1,
    })),
    links: links.map(linkOf),
  };
}

/** "missing" when there is no such space, and null if it could not be read. */
export async function readSpaceGraph(
  id: string,
  after: number,
  filters: Filters,
): Promise<Mapped | "missing" | null> {
  // Twice: the links of what was just written are sent after its text is.
  await savesDone();
  await savesDone();
  const path = { space_id: id };
  const [space, read, marking] = await Promise.all([
    spacesOne({ path }),
    graphSpaceGraph({ path, query: { after, ...asQuery(filters) } }),
    readMarking(),
  ]);
  if (space.response?.status === 404) {
    return "missing";
  }
  if (!space.data || !read.data || !marking) {
    return null;
  }
  return {
    ...marking,
    space: space.data,
    graph: graphOf(read.data),
    total: read.data.total,
    next: read.data.next,
  };
}

/**
 * The best note of the space with this in its name among all the filters leave,
 * drawn or not. Null when there is none, and "failed" when nothing answered.
 */
export async function findInSpace(
  id: string,
  name: string,
  filters: Filters,
): Promise<SpaceMatch | null | "failed"> {
  const found = await graphFindInSpaceGraph({
    path: { space_id: id },
    body: { name, ...asQuery(filters) },
  });
  return found.response?.ok ? (found.data ?? null) : "failed";
}
