import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { SearchScreen } from "./SearchScreen";

const NOTE = "11111111-1111-4111-8111-111111111111";
const PARAGRAPH = "22222222-2222-4222-8222-222222222222";
const MATCH = {
  note_id: NOTE,
  name: "Hidden rivers",
  paragraph_id: PARAGRAPH,
  snippet: "Founded because of water.",
  type_name: "Book",
  spaces: [],
  edited_at: "2020-12-24T10:00:00Z",
  matched_by: "words",
};

afterEach(() => {
  cleanup();
  window.history.replaceState(null, "", "/");
});

function ok(body: unknown) {
  return { status: 200, body };
}

function found(...notes: unknown[]) {
  return ok({ notes, meaning: "used" });
}

function type(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

function open(answer: Parameters<typeof fakeApi>[0]["/search"]) {
  const answers = { "/note-types": ok([{ id: "b1", name: "Book" }]) };
  const all = { ...answers, "/search": answer };
  const sent = fakeApi(all);
  render(<SearchScreen />);
  return { sent, all };
}

test("before any words it says what can be searched", () => {
  open("never");

  expect(screen.getByText("Search everything you wrote")).toBeDefined();
  expect(document.activeElement).toBe(screen.getByLabelText("Words to find"));
});

test("it says it is loading", () => {
  open("never");
  type("Words to find", "water");

  expect(screen.getByRole("status").textContent).toBe("Loading results…");
});

test("with no matches it says what to try", async () => {
  open(found());
  type("Words to find", "lighthouse");

  expect(await screen.findByText("Nothing matches")).toBeDefined();
  expect(screen.getByRole("status").textContent).toBe("0 results");
});

test("when nothing answers it says so, and can try again", async () => {
  const { all } = open("down");
  type("Words to find", "water");
  await screen.findByRole("alert");

  all["/search"] = found(MATCH);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByText("1 result")).toBeDefined();
});

test("the chosen type is sent, and can be cleared", async () => {
  const { sent } = open(found());
  await screen.findByRole("option", { name: "Book" });
  type("Type", "b1");
  type("Words to find", "water");
  await screen.findByText("Nothing matches");

  expect(sent.at(-1)?.body).toContain('"type_id":"b1"');

  fireEvent.click(screen.getByRole("button", { name: "Clear filters" }));
  await waitFor(() => {
    expect(sent.at(-1)?.body).toContain('"type_id":null');
  });
});

test("opening a result goes to the matching paragraph", async () => {
  open(found(MATCH));
  type("Words to find", "water");

  fireEvent.click(await screen.findByRole("link", { name: "Hidden rivers" }));

  expect(window.location.pathname).toBe(`/notes/${NOTE}`);
  expect(window.location.hash).toBe(`#paragraph-${PARAGRAPH}`);
});

test("a result says its type and when it was edited", async () => {
  open(found(MATCH));
  type("Words to find", "water");

  expect(await screen.findByText("Book · 24 December 2020")).toBeDefined();
});

test("a result without a type says only when it was edited", async () => {
  open(found({ ...MATCH, type_name: null }));
  type("Words to find", "water");

  expect(await screen.findByText("24 December 2020")).toBeDefined();
});

test("a result says which spaces its note is in", async () => {
  open(found({ ...MATCH, spaces: ["River story"] }));
  type("Words to find", "water");

  const about = "River story · Book · 24 December 2020";
  expect(await screen.findByText(about)).toBeDefined();
});

test("the words are kept for coming back, and not put in the address", async () => {
  open(found(MATCH));
  type("Words to find", "water");
  await screen.findByText("1 result");
  cleanup();

  render(<SearchScreen />);

  expect(screen.getByDisplayValue("water")).toBeDefined();
  expect(window.location.href).not.toContain("water");
});

test("matches by meaning are not shown until they can be labelled", async () => {
  open(found({ ...MATCH, matched_by: "meaning" }));
  type("Words to find", "water");

  expect(await screen.findByText("Nothing matches")).toBeDefined();
});
