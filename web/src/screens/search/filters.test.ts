import { expect, test } from "vitest";

import { editedBetween, NO_FILTERS } from "./filters";

const NOW = new Date(2026, 11, 27, 15, 30);
const midnight = (day: number) => new Date(2026, 11, day).toISOString();

test("any time sets no limit", () => {
  expect(editedBetween(NO_FILTERS, NOW)).toEqual({
    edited_from: null,
    edited_before: null,
  });
});

test("the past week is today and the six days before", () => {
  const filters = { ...NO_FILTERS, when: "week" as const };
  expect(editedBetween(filters, NOW).edited_from).toBe(midnight(21));
});

test("a range includes both of its days, and an empty end is open", () => {
  const range = { ...NO_FILTERS, when: "range" as const, from: "2026-12-01" };
  expect(editedBetween({ ...range, to: "2026-12-03" }, NOW)).toEqual({
    edited_from: midnight(1),
    edited_before: midnight(4),
  });
  expect(editedBetween(range, NOW).edited_before).toBeNull();
});
