import { describe, expect, it } from "vitest";

import { storableContent, storableText } from "./storable";

describe("storableText", () => {
  it("drops the null and half of a surrogate pair", () => {
    expect(storableText("a\0b\ud800c\udc00d")).toBe("abcd");
  });

  it("keeps every character of other languages and emoji", () => {
    const words = "हिन्दी தமிழ் 👩🏽‍💻 🇮🇳 𠜎 cafe\u0301\n\ttab";
    expect(storableText(words)).toBe(words);
  });
});

describe("storableContent", () => {
  it("leaves out a run of text that had nothing else", () => {
    const content = {
      type: "doc",
      content: [{ type: "paragraph", content: [{ type: "text", text: "\0" }] }],
    };
    expect(storableContent(content)).toEqual({
      type: "doc",
      content: [{ type: "paragraph", content: [] }],
    });
  });
});
