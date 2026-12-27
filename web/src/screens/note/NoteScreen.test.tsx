import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { NoteScreen } from "./NoteScreen";

const NOTE = "11111111-1111-4111-8111-111111111111";
const PATH = `/notes/${NOTE}`;

afterEach(cleanup);

function paragraph(type: string, text: string, id: string) {
  return { type, attrs: { id }, content: [{ type: "text", text }] };
}

function stored(content: unknown) {
  return {
    status: 200,
    body: { version: { id: NOTE, content }, paragraphs: [] },
  };
}

const TEXT = {
  type: "doc",
  content: [
    paragraph("heading", "Rivers", "22222222-2222-4222-8222-222222222222"),
    paragraph("paragraph", "Covered.", "33333333-3333-4333-8333-333333333333"),
  ],
};

function open(fresh = false) {
  const address = { id: NOTE, fresh };
  render(<NoteScreen address={address} />);
}

test("it says it is loading until the note arrives", () => {
  fakeApi({ [PATH]: "never" });
  open();

  expect(screen.getByRole("status").textContent).toBe("Loading the note");
});

test("a new note is empty, and nothing is stored by opening it", async () => {
  const sent = fakeApi({ [PATH]: { status: 404 } });
  open(true);

  const text = await screen.findByRole("textbox", { name: "Note text" });
  expect(text.textContent).toBe("");
  expect(text.querySelector("[data-placeholder='Untitled']")).not.toBeNull();
  expect(screen.getByRole("toolbar", { name: "Formatting" })).toBeDefined();
  expect(sent.map(({ path }) => path)).toEqual([PATH]);
});

test("it shows the stored text", async () => {
  fakeApi({ [PATH]: stored(TEXT) });
  open();

  const text = await screen.findByRole("textbox", { name: "Note text" });
  expect(text.querySelector("h1")?.textContent).toBe("Rivers");
  expect(text.textContent).toContain("Covered.");
});

test("Escape leaves the text for the toolbar", async () => {
  fakeApi({ [PATH]: stored(TEXT) });
  open();
  const text = await screen.findByRole("textbox", { name: "Note text" });

  fireEvent.keyDown(text, { key: "Escape" });

  expect(document.activeElement).toBe(
    screen.getByRole("combobox", { name: "Paragraph style" }),
  );
});

test("when nothing answers it says so, and can try again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = { [PATH]: "down" };
  fakeApi(answers);
  open();
  await screen.findByRole("alert");

  answers[PATH] = stored(TEXT);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByRole("textbox")).toBeDefined();
});

test.each([
  [{ status: 404 }, "There is no such note"],
  [
    stored({ type: "doc", content: [{ type: "table" }] }),
    "This note cannot be shown here",
  ],
])("a note that cannot open is not editable: %o", async (answer, title) => {
  fakeApi({ [PATH]: answer });
  open();

  expect(await screen.findByRole("heading", { name: title })).toBeDefined();
  expect(screen.queryByRole("textbox")).toBeNull();
});
