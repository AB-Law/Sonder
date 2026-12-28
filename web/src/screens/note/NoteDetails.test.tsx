import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { afterEach, expect, test } from "vitest";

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
  await screen.findByRole("alert");

  answers["/note-types"] = ok([]);
  answers[PROPERTIES] = properties(null);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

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
