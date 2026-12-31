import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { useState } from "react";
import { afterEach, expect, test } from "vitest";

import { matching } from "../../test/browser";
import { fakeApi } from "../../test/fakeApi";
import { NoteDetails } from "./NoteDetails";

const PROPERTIES = "/notes/n1/properties";
const PAGES = { id: "f1", name: "Pages", kind: "number", choices: [] };
const BOOK = { id: "b1", name: "Book", fields: [PAGES] };

afterEach(cleanup);

function ok(body: unknown) {
  return { status: 200, body };
}

function properties(typeId: string | null, values: object = {}) {
  return ok({ note_id: "n1", type_id: typeId, values });
}

function Details({ stored }: { stored: boolean }) {
  const [open, setOpen] = useState(false);
  return (
    <NoteDetails noteId="n1" stored={stored} open={open} onOpen={setOpen} />
  );
}

function open(stored = true) {
  render(<Details stored={stored} />);
  fireEvent.click(screen.getByRole("button", { name: "Details" }));
}

test("a note not stored yet asks for some writing first", () => {
  const sent = fakeApi({});
  open(false);

  expect(screen.getByText(/Write something first/)).toBeDefined();
  expect(sent).toEqual([]);
});

test("it says it is loading", () => {
  fakeApi({ "/note-types": "never", [PROPERTIES]: "never" });
  open();

  expect(screen.getByText("Loading details…")).toBeDefined();
});

test("when nothing answers it says so, and can try again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {};
  fakeApi(answers);
  open();
  const words = await screen.findByText("Details did not load.");

  answers["/note-types"] = ok([]);
  answers[PROPERTIES] = properties(null);
  const failed = within(words.closest("div") ?? document.body);
  fireEvent.click(failed.getByRole("button", { name: "Try again" }));

  expect(await screen.findByText("Make your first type")).toBeDefined();
});

test("choosing a type shows its fields, and a value is saved", async () => {
  const sent = fakeApi({
    "/note-types": ok([BOOK]),
    [`GET ${PROPERTIES}`]: properties(null),
    "/notes/n1/type": properties("b1"),
    [`PATCH ${PROPERTIES}`]: properties("b1", { f1: 320 }),
  });
  open();

  fireEvent.change(await screen.findByRole("combobox", { name: "Type" }), {
    target: { value: "b1" },
  });
  const pages = await screen.findByRole("spinbutton", { name: "Pages" });
  fireEvent.change(pages, { target: { value: "320" } });
  fireEvent.blur(pages);

  await screen.findByText("Saved");
  expect(sent.at(-1)?.body).toBe('{"values":{"f1":320}}');
});

test("a value that was not saved is said", async () => {
  fakeApi({
    "/note-types": ok([BOOK]),
    [`GET ${PROPERTIES}`]: properties("b1"),
    [`PATCH ${PROPERTIES}`]: "down",
  });
  open();
  const pages = await screen.findByRole("spinbutton", { name: "Pages" });

  fireEvent.change(pages, { target: { value: "3" } });
  fireEvent.keyDown(pages, { key: "Enter" });

  expect(
    await screen.findByText("That was not saved. Try again."),
  ).toBeDefined();
});

function panel() {
  return screen.queryByRole("complementary", { name: "Details" });
}

function toggle(from: Element = document.body, extra: object = {}) {
  fireEvent.keyDown(from, { key: "\\", ctrlKey: true, ...extra });
}

test("Ctrl or Cmd and backslash opens and closes it", () => {
  fakeApi({});
  render(<Details stored={false} />);

  toggle();
  expect(panel()).not.toBeNull();
  toggle(document.body, { ctrlKey: false, metaKey: true });
  expect(panel()).toBeNull();
  // AltGr, which types a backslash on some keyboards.
  toggle(document.body, { altKey: true });
  expect(panel()).toBeNull();
});

test("where it covers the text it takes the focus, and Escape gives it back", () => {
  fakeApi({});
  open(false);
  const close = screen.getByRole("button", { name: "Close" });
  expect(document.activeElement).toBe(close);

  fireEvent.keyDown(close, { key: "Escape" });

  expect(panel()).toBeNull();
  expect(document.activeElement).toBe(
    screen.getByRole("button", { name: "Details" }),
  );
});

test("where it covers the text, leaving it with the keyboard closes it", () => {
  fakeApi({});
  open(false);
  const button = screen.getByRole("button", { name: "Details" });

  act(() => {
    button.focus();
  });

  expect(panel()).toBeNull();
  expect(document.activeElement).toBe(button);
});

test("beside the text it takes no focus and stays open", () => {
  matching.add("(min-width: 1001px)");
  fakeApi({});
  open(false);
  const button = screen.getByRole("button", { name: "Details" });
  expect(document.activeElement).not.toBe(
    screen.getByRole("button", { name: "Close" }),
  );

  act(() => {
    button.focus();
  });

  expect(panel()).not.toBeNull();
});

test("a journal page offers no type, and deletes itself by date", () => {
  fakeApi({});
  render(
    <NoteDetails
      journal="Sunday, 27 December 2026"
      noteId="n1"
      stored
      open
      onOpen={() => null}
    />,
  );

  expect(screen.getByText("Who may read it")).toBeDefined();
  expect(screen.getByRole("button", { name: "History" })).toBeDefined();
  expect(screen.queryByRole("button", { name: "Delete note" })).toBeNull();
  expect(screen.getByRole("button", { name: "Delete page" })).toBeDefined();
  expect(screen.queryByText("Loading details…")).toBeNull();
});
