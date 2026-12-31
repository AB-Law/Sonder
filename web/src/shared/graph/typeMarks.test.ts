import { expect, test } from "vitest";

import { typeMarks } from "./typeMarks";

test("no two types have the same letters", () => {
  const names = ["Person", "Place", "Plan", "Pla", "P", "Pl", "PL ace"];
  const marks = typeMarks(names);

  const letters = [...marks.values()].map((mark) => mark.letters);
  expect(new Set(letters).size).toBe(names.length);
});

test("a new type does not change an older one's mark", () => {
  const before = typeMarks(["Person", "Place"]);
  const after = typeMarks(["Person", "Place", "Pet"]);

  expect(after.get("Place")).toEqual(before.get("Place"));
});
