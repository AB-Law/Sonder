import { expect, test } from "vitest";

import { linkedSentence } from "./linkedSentence";

test("it keeps only the sentence with the link", () => {
  expect(linkedSentence("One. Two Rivers here. Three.", "Rivers")).toEqual({
    before: "Two ",
    link: "Rivers",
    after: " here.",
  });
});

test("a full stop in the name does not cut it", () => {
  expect(linkedSentence("Ask Dr. No today. Bye.", "Dr. No")).toEqual({
    before: "Ask ",
    link: "Dr. No",
    after: " today.",
  });
});

test("after a rename the whole paragraph is shown", () => {
  expect(linkedSentence("See the old name. Then.", "New name")).toEqual({
    before: "See the old name. Then.",
    link: "",
    after: "",
  });
});

test("a sentence that starts with the name is still cut from the one before", () => {
  expect(linkedSentence("Nobody knows. Rivers flood.", "Rivers")).toEqual({
    before: "",
    link: "Rivers",
    after: " flood.",
  });
});
