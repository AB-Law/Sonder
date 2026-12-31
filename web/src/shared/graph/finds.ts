/** Adds what AI found to a graph. See README.md. */
import type { Finds } from "../../api/client";
import type { Filters } from "./filters";
import type { Graph, GraphNote, MentionLink } from "./model";
import { FOUND_STEPS } from "./places";

/** The most dots a view draws, finds included. */
export const MOST_DOTS = 500;

/** A find has no type or tag, and is never yours. */
export function hidesFinds({ type, tag, by }: Filters): boolean {
  return type !== "" || tag !== "" || by === "you";
}

/** The notes to ask about, best first, and how many other dots there are. */
export function askedFor(graph: Graph) {
  const notes = graph.notes.filter((note) => !note.group);
  return {
    note_ids: notes.map((note) => note.id),
    other_dots: graph.notes.length - notes.length,
  };
}

/** The finds that join a drawn note, as far as there is room, after the notes. */
export function withFinds(graph: Graph, { items }: Finds): Graph {
  const drawn = new Set(
    graph.notes.filter((note) => !note.group).map((note) => note.id),
  );
  const dots: GraphNote[] = [];
  const joins: MentionLink[] = [];
  for (const item of items) {
    const here = item.joins.filter((join) => drawn.has(join.note_id));
    if (here.length === 0 || graph.notes.length + dots.length >= MOST_DOTS) {
      continue;
    }
    dots.push({
      id: item.entity_id,
      name: item.name,
      type: null,
      steps: FOUND_STEPS,
      found: item.kind,
    });
    joins.push(
      ...here.map((join) => ({
        id: `${item.entity_id} ${join.note_id}`,
        from: item.entity_id,
        to: join.note_id,
        asName: join.as_name,
        passageId: join.passage_id,
        passageText: join.passage_text,
      })),
    );
  }
  return {
    notes: [...graph.notes, ...dots],
    links: [...graph.links, ...joins],
  };
}
