/** Which dot an arrow key moves to: the nearest one that way. */
import type { Place } from "./places";

const WAYS: Partial<Record<string, readonly [number, number]>> = {
  ArrowLeft: [-1, 0],
  ArrowRight: [1, 0],
  ArrowUp: [0, -1],
  ArrowDown: [0, 1],
};

/** Null if the key is not an arrow, or nothing lies that way. */
export function dotThatWay(
  places: Map<string, Place>,
  from: string,
  key: string,
): string | null {
  const way = WAYS[key];
  const here = places.get(from);
  if (!way || !here) {
    return null;
  }
  let best: string | null = null;
  let score = Infinity;
  for (const [id, place] of places) {
    const dx = place.x - here.x;
    const dy = place.y - here.y;
    const along = dx * way[0] + dy * way[1];
    const across = Math.abs(dx * way[1] - dy * way[0]);
    if (along > 0 && along + 2 * across < score) {
      best = id;
      score = along + 2 * across;
    }
  }
  return best;
}
