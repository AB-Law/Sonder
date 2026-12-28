import { expect, test } from "vitest";

import { parts } from "./highlight";

function marked(text: string, query: string): string[] {
  return parts(text, query)
    .filter((part) => part.found)
    .map((part) => part.text);
}

test.each([
  ["Water under the watermill", "water", ["Water"]],
  [
    "the old river, by the bridge",
    '"old river" bridge',
    ["old river", "bridge"],
  ],
  ["salt water or rain", "rain or -water", ["rain"]],
  ["a café (closed)", "café (", ["café"]],
  ["nothing here", '-"nothing" or', []],
])("in %s, %s marks %j", (text, query, expected) => {
  expect(marked(text, query)).toEqual(expected);
});

test("no text is lost in cutting it up", () => {
  const text = "Water, and more water.";
  expect(
    parts(text, "water")
      .map((part) => part.text)
      .join(""),
  ).toBe(text);
});
