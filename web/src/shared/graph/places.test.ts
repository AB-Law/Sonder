import { expect, test } from "vitest";

import type { Graph } from "./model";
import { placesFor, WIDE } from "./places";

function graph(count: number): Graph {
  const notes = Array.from({ length: count }, (_, index) => ({
    id: String(index),
    name: "",
    type: null,
    steps: index === 0 ? 0 : index < count / 2 ? 1 : 2,
  }));
  return { notes, links: [] };
}

test("500 notes each get a place of their own, the middle one at 0, 0", () => {
  const places = placesFor(graph(501), WIDE);

  expect(places.get("0")).toEqual({ x: 0, y: 0 });
  const spots = [...places.values()].map(
    ({ x, y }) => `${String(x)},${String(y)}`,
  );
  expect(new Set(spots).size).toBe(501);
});
