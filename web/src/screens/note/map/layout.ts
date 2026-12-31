/** Where each box goes. The middle of the map is 0, 0, in pixels. */
import type { Place } from "../../../api/client";
import { otherName, type MapLink } from "./links";

export interface MapBox {
  id: string;
  name: string;
  place: Place;
  /** The open note itself. */
  center: boolean;
  /** The linked note was deleted, so its place cannot be saved. */
  removed: boolean;
}

export interface Spread {
  across: number;
  down: number;
  /** Half a box and some air, kept around the farthest one. */
  marginX: number;
  marginY: number;
}

export const WIDE: Spread = {
  across: 260,
  down: 180,
  marginX: 100,
  marginY: 40,
};
export const NARROW: Spread = {
  across: 110,
  down: 170,
  marginX: 75,
  marginY: 40,
};

const FARTHEST = 2000;
/** How many boxes the first ring holds. The next holds twice as many. */
const RING = 9;
/** No more linked notes than this get a box. The list has them all. */
export const MOST_BOXES = 50;

function within(value: number): number {
  return Math.max(-FARTHEST, Math.min(FARTHEST, value));
}

export function moved(from: Place, x: number, y: number): Place {
  return { x: within(from.x + x), y: within(from.y + y) };
}

/** A box never placed goes on a ring around the middle, or one further out. */
function onRing(index: number, count: number, spread: Spread): Place {
  let ring = 1;
  let before = 0;
  while (index >= before + ring * RING) {
    before += ring * RING;
    ring += 1;
  }
  const here = Math.min(ring * RING, count - before);
  const angle = -0.75 * Math.PI + ((index - before) * 2 * Math.PI) / here;
  return {
    x: Math.round(Math.cos(angle) * spread.across * ring),
    y: Math.round(Math.sin(angle) * spread.down * ring),
  };
}

export interface Drawing {
  noteId: string;
  name: string;
  links: MapLink[];
  /** Saved places, and those moved since. */
  places: ReadonlyMap<string, Place>;
  spread: Spread;
}

export interface Boxes {
  boxes: MapBox[];
  /** How many notes are linked, with a box or not. */
  linked: number;
}

/** One box for the note, and one for each note linked either way. */
export function boxesFor(drawing: Drawing): Boxes {
  const { noteId, name, links, places, spread } = drawing;
  const others = new Map(links.map((each) => [each.otherId, each]));
  others.delete(noteId);
  // Those you have placed come first, so the limit never hides them.
  const kept = [...others]
    .sort(([a], [b]) => Number(places.has(b)) - Number(places.has(a)))
    .slice(0, MOST_BOXES);
  const center: MapBox = {
    id: noteId,
    name: name || "Untitled",
    place: places.get(noteId) ?? { x: 0, y: 0 },
    center: true,
    removed: false,
  };
  const boxes = kept.map(([id, each], index) => ({
    id,
    name: otherName(each),
    place: places.get(id) ?? onRing(index, kept.length, spread),
    center: false,
    removed: each.otherName === null,
  }));
  return { boxes: [center, ...boxes], linked: others.size };
}

/** How big the board must be for every box to be reachable. */
export function boardSize(boxes: MapBox[], spread: Spread) {
  const x = Math.max(...boxes.map((box) => Math.abs(box.place.x)));
  const y = Math.max(...boxes.map((box) => Math.abs(box.place.y)));
  return {
    minWidth: 2 * (x + spread.marginX),
    minHeight: 2 * (y + spread.marginY),
  };
}
