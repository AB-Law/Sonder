import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { NoteScreen } from "./NoteScreen";

const NOTE = "11111111-1111-4111-8111-111111111111";

afterEach(cleanup);

/** Opens a note that holds one paragraph, with the cursor at its start. */
async function open(): Promise<HTMLElement> {
  const paragraph = {
    type: "paragraph",
    attrs: { id: "22222222-2222-4222-8222-222222222222" },
    content: [{ type: "text", text: "Covered." }],
  };
  const content = { type: "doc", content: [paragraph] };
  fakeApi({
    [`/notes/${NOTE}`]: {
      status: 200,
      body: { version: { id: NOTE, content }, paragraphs: [] },
    },
  });
  render(<NoteScreen address={{ id: NOTE, fresh: false }} />);
  return screen.findByRole("textbox", { name: "Note text" });
}

test.each([
  ["Bold", "strong"],
  ["Italic", "em"],
  ["Underline", "u"],
  ["Strikethrough", "s"],
  ["Highlight", "mark"],
])("%s is switched on for what is typed next", async (name) => {
  await open();
  const button = screen.getByRole("button", { name });

  fireEvent.click(button);

  expect(button.getAttribute("aria-pressed")).toBe("true");
});

test.each([
  ["Bulleted list", "ul li"],
  ["Numbered list", "ol li"],
  ["Centre", "p[style*='text-align: center']"],
])("%s changes the paragraph, and changes it back", async (name, shown) => {
  const text = await open();
  const button = screen.getByRole("button", { name });

  fireEvent.click(button);
  expect(text.querySelector(shown)).not.toBeNull();
  fireEvent.click(button);
  expect(text.querySelector(shown)).toBeNull();
});

test("Divider adds a line", async () => {
  const text = await open();

  fireEvent.click(screen.getByRole("button", { name: "Divider" }));

  expect(text.querySelector("hr")).not.toBeNull();
});

test.each([
  ["Font", "mono"],
  ["Text size", "large"],
  ["Paragraph style", "quote"],
])("%s shows the choice", async (name, value) => {
  await open();
  const list = screen.getByRole("combobox", { name });

  fireEvent.change(list, { target: { value } });

  expect(list).toHaveProperty("value", value);
});
