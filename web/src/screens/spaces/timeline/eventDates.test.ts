import { expect, test } from "vitest";

import { readDate, writtenDate } from "./eventDates";

test.each([
  ["14 October 1912", "1912-10-14"],
  [" 2 mar 1911 ", "1911-03-02"],
  ["October 1912", "1912-10"],
  ["1912", "1912"],
  ["800", "0800"],
  ["1912-10-14", "1912-10-14"],
  ["29 February 1912", "1912-02-29"],
])("reads %s", (typed, stored) => {
  expect(readDate(typed)).toBe(stored);
});

test.each([
  "",
  "the winter after",
  "30 February 1912",
  "1912-13",
  "14 1912",
  "0",
  "Octember 1912",
])("refuses %s", (typed) => {
  expect(readDate(typed)).toBeNull();
});

test("writes a date back as it is said", () => {
  expect(writtenDate("1911-03-02")).toBe("2 March 1911");
  expect(writtenDate("1912-10")).toBe("October 1912");
  expect(writtenDate("0800")).toBe("800");
});
