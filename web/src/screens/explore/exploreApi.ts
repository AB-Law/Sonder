/** Reads the graph around one note, and the types that mark its dots. */
import { graphNearNote, type NearGraph } from "../../api/client";
import type { Graph } from "../../shared/graph/model";
import { savesDone } from "../../shared/pendingSaves";
import { allTypes } from "../../shared/typeApi";

export interface Explored {
  graph: Graph;
  /** Every type a dot can have, in the order their marks are given. */
  typeNames: string[];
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
    links: links.map((link) => ({
      id: link.id,
      from: link.from_note_id,
      to: link.to_note_id,
      kind: link.kind,
      origin: link.origin,
      passageId: link.passage_id,
      passageText: link.passage_text,
    })),
  };
}

export async function readNear(
  noteId: string,
  after: number,
): Promise<Read | null> {
  // Twice: the links of what was just written are sent after its text is.
  await savesDone();
  await savesDone();
  const [near, types] = await Promise.all([
    graphNearNote({ path: { note_id: noteId }, query: { after } }),
    allTypes(),
  ]);
  if (near.response?.status === 404) {
    return "missing";
  }
  if (!near.data || !types) {
    return null;
  }
  return {
    graph: graphOf(near.data),
    typeNames: [...types.map((type) => type.name), "Journal", "Inbox"],
    total: near.data.total,
    next: near.data.next,
  };
}
