/** Where each box goes. The middle of the map is 0, 0, in pixels. */
import type { OutgoingLink, Place } from "../../../api/client";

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
const CROWDED = 8;

function within(value: number): number {
  return Math.max(-FARTHEST, Math.min(FARTHEST, value));
}

export function moved(from: Place, x: number, y: number): Place {
  return { x: within(from.x + x), y: within(from.y + y) };
}

/** A box never placed goes on a ring around the middle, further when crowded. */
function onRing(index: number, count: number, spread: Spread): Place {
  const angle = -0.75 * Math.PI + (index * 2 * Math.PI) / count;
  const grow = Math.max(1, count / CROWDED);
  return {
    x: Math.round(Math.cos(angle) * spread.across * grow),
    y: Math.round(Math.sin(angle) * spread.down * grow),
  };
}

export interface Drawing {
  noteId: string;
  name: string;
  links: OutgoingLink[];
  /** Saved places, and those moved since. */
  places: ReadonlyMap<string, Place>;
  spread: Spread;
}

/** One box for the note, and one for each note it links to. */
export function boxesFor(drawing: Drawing): MapBox[] {
  const { noteId, name, links, places, spread } = drawing;
  const targets = new Map(
    links.map(({ link, target_name }) => [link.to_note_id, target_name]),
  );
  targets.delete(noteId);
  const center: MapBox = {
    id: noteId,
    name: name || "Untitled",
    place: places.get(noteId) ?? { x: 0, y: 0 },
    center: true,
    removed: false,
  };
  const others = [...targets].map(([id, target], index) => ({
    id,
    name: target === null ? "Deleted note" : target || "Untitled",
    place: places.get(id) ?? onRing(index, targets.size, spread),
    center: false,
    removed: target === null,
  }));
  return [center, ...others];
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
