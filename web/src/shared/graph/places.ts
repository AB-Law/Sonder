/**
 * Where each note goes: the middle one, if there is one, at 0, 0, the others on
 * rings around it, nearest first. A note two steps out sits towards the one
 * that leads to it, and what AI found goes outside the notes.
 */
import type { Graph, GraphNote } from "./model";

export interface Place {
  x: number;
  y: number;
}

/** How far the rings are stretched each way, to suit the screen's shape. */
export interface Spread {
  across: number;
  down: number;
}

export const WIDE: Spread = { across: 1.4, down: 0.85 };
export const NARROW: Spread = { across: 0.65, down: 1.1 };

const FIRST_RADIUS = 200;
const RING_GAP = 150;
/** The room along a ring that one note and its name need. */
const ROOM = 130;
const TURN = 2 * Math.PI;
/** The `steps` of a find, so that adding finds moves no note. */
export const FOUND_STEPS = 3;

/** The angle of each note a step further in, by the notes it is linked to. */
function anglesTowards(graph: Graph, angles: Map<string, number>) {
  const towards = new Map<string, number>();
  for (const { from, to } of graph.links) {
    for (const [near, far] of [
      [from, to],
      [to, from],
    ] as const) {
      const angle = angles.get(near);
      if (angle !== undefined && !towards.has(far)) {
        towards.set(far, angle);
      }
    }
  }
  return towards;
}

/** Fills rings from `ring` on. Answers the first ring left free. */
function fill(notes: GraphNote[], ring: number, angles: Map<string, number>) {
  let at = 0;
  let next = ring;
  while (at < notes.length) {
    const radius = FIRST_RADIUS + next * RING_GAP;
    const here = notes.slice(at, at + Math.floor((TURN * radius) / ROOM));
    here.forEach((note, index) => {
      // Each ring is turned a little, so names do not line up.
      angles.set(
        note.id,
        -0.75 * Math.PI + next * 0.3 + (index * TURN) / here.length,
      );
    });
    at += here.length;
    next += 1;
  }
  return next;
}

export function placesFor(graph: Graph, spread: Spread): Map<string, Place> {
  const places = new Map<string, Place>();
  const angles = new Map<string, number>();
  const rings = new Map<string, number>();
  let ring = 0;
  for (const steps of [1, 2, FOUND_STEPS]) {
    const towards = anglesTowards(graph, angles);
    const notes = graph.notes
      .filter((note) => note.steps === steps)
      .sort((a, b) => (towards.get(a.id) ?? 0) - (towards.get(b.id) ?? 0));
    const next = fill(notes, ring, angles);
    for (let one = ring, at = 0; one < next; one += 1) {
      const radius = FIRST_RADIUS + one * RING_GAP;
      const fits = Math.floor((TURN * radius) / ROOM);
      notes.slice(at, at + fits).forEach((note) => rings.set(note.id, radius));
      at += fits;
    }
    ring = next;
  }
  for (const note of graph.notes) {
    const radius = rings.get(note.id) ?? 0;
    const angle = angles.get(note.id) ?? 0;
    places.set(note.id, {
      x: Math.round(Math.cos(angle) * radius * spread.across),
      y: Math.round(Math.sin(angle) * radius * spread.down),
    });
  }
  return places;
}
