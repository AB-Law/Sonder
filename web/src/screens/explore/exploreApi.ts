/** Reads the graph around one note, and the types that mark its dots. */
import {
  graphFindNear,
  graphNearNote,
  type NearGraph,
  type NearMatch,
} from "../../api/client";
import { asQuery, type Filters } from "../../shared/graph/filters";
import type { Graph } from "../../shared/graph/model";
import { linkOf, readMarking, type Marking } from "../../shared/graph/reading";
import { savesDone } from "../../shared/pendingSaves";

export interface Explored extends Marking {
  graph: Graph;
  /** Notes within two links, not counting the middle one. */
  total: number;
  /** Where the next ones start, or null when there are none. */
  next: number | null;
}

/** "missing" is a note that is not there, or has nothing stored yet. */
export type Read = Explored | "missing";

function graphOf({ notes, links }: NearGraph): Graph {
  return {
    notes: notes.map((note) => ({
      id: note.id,
      name: note.name,
      type: note.type_name,
      steps: note.steps,
    })),
    links: links.map(linkOf),
  };
}

export async function readNear(
  noteId: string,
  after: number,
  filters: Filters,
): Promise<Read | null> {
  // Twice: the links of what was just written are sent after its text is.
  await savesDone();
  await savesDone();
  const [near, marking] = await Promise.all([
    graphNearNote({
      path: { note_id: noteId },
      query: { after, ...asQuery(filters) },
    }),
    readMarking(),
  ]);
  if (near.response?.status === 404) {
    return "missing";
  }
  if (!near.data || !marking) {
    return null;
  }
  return {
    ...marking,
    graph: graphOf(near.data),
    total: near.data.total,
    next: near.data.next,
  };
}

/**
 * The best note with this in its name among all the filters leave, drawn or
 * not. Null when there is none, and "failed" when nothing answered.
 */
export async function findNear(
  noteId: string,
  name: string,
  filters: Filters,
): Promise<NearMatch | null | "failed"> {
  const found = await graphFindNear({
    path: { note_id: noteId },
    body: { name, ...asQuery(filters) },
  });
  return found.response?.ok ? (found.data ?? null) : "failed";
}
