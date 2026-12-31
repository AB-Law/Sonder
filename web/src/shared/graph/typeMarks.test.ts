import { expect, test } from "vitest";

import { typeMarks } from "./typeMarks";

test("no two types have the same letters", () => {
  const names = ["Person", "Place", "Plan", "Pla", "P", "Pl", "PL ace"];
  const marks = typeMarks(names);

  const letters = [...marks.values()].map((mark) => mark.letters);
  expect(new Set(letters).size).toBe(names.length);
});

test("types that start alike are still told apart", () => {
  const marks = typeMarks(["Theme", "Theory"]);

  expect(marks.get("Theme")?.letters).toBe("Th");
  expect(marks.get("Theory")?.letters).toBe("Te");
});
