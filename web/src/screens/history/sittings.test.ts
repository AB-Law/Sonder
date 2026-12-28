import { expect, test } from "vitest";

import { compare } from "../../shared/compare";
import type { VersionSummary } from "./historyApi";
import { sittings } from "./sittings";

function version(
  number: number,
  minute: number,
  basedOn = number - 1,
): VersionSummary {
  return {
    id: String(number),
    number,
    based_on_id: basedOn > 0 ? String(basedOn) : null,
    created_at: new Date(Date.UTC(2026, 0, 1, 10, minute)).toISOString(),
  };
}

function shape(found: ReturnType<typeof sittings>) {
  return found.map(({ last, earlier }) => [
    last.id,
    ...earlier.map((v) => v.id),
  ]);
}

test("saves close together are one sitting, and a break starts another", () => {
  const newestFirst = [version(3, 30), version(2, 1), version(1, 0)];

  expect(shape(sittings(newestFirst, new Set()))).toEqual([["3"], ["2", "1"]]);
});

test("a text the next one was not written from keeps its own entry", () => {
  const newestFirst = [version(3, 2, 1), version(2, 1), version(1, 0)];

  expect(shape(sittings(newestFirst, new Set()))).toEqual([["3"], ["2", "1"]]);
});

test("a kept version gets its own entry", () => {
  const newestFirst = [version(3, 2), version(2, 1), version(1, 0)];

  expect(shape(sittings(newestFirst, new Set(["2"])))).toEqual([
    ["3"],
    ["2", "1"],
  ]);
});

test("the comparison marks what would come back and what would go", () => {
  const doc = (...words: string[]) => ({ type: "doc", content: words });

  expect(compare(doc("a", "old", "c"), doc("a", "c", "new"))).toEqual([
    { change: "same", blocks: ["a"] },
    { change: "back", blocks: ["old"] },
    { change: "same", blocks: ["c"] },
    { change: "gone", blocks: ["new"] },
  ]);
});
