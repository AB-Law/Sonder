import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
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

const BY_MEANING = {
  ...MATCH,
  note_id: "33333333-3333-4333-8333-333333333333",
  name: "On ambition",
  snippet: "Ambition is a room that gets smaller.",
  matched_by: "meaning",
};
const OFF = /AI on this computer is not running/;

function group(name: RegExp) {
  return within(screen.getByRole("list", { name }));
}

test("matches are labelled by words or by meaning", async () => {
  open(found(MATCH, BY_MEANING));
  type("Words to find", "water");

  expect(await screen.findByText("2 results")).toBeDefined();
  const words = group(/^Has your words 1$/);
  expect(words.getByRole("link", { name: "Hidden rivers" })).toBeDefined();
  const close = group(/Close in meaning 1$/);
  expect(close.getByRole("link", { name: "On ambition" })).toBeDefined();
  expect(close.getByText(`“${BY_MEANING.snippet}”`)).toBeDefined();
  expect(screen.getByText("AI")).toBeDefined();
  expect(screen.queryByText(OFF)).toBeNull();
});

test("with only matches by meaning it says no note has the words", async () => {
  open(found(BY_MEANING));
  type("Words to find", "wanting power");

  const none = "No note has the words “wanting power”.";
  expect(await screen.findByText(none)).toBeDefined();
  expect(screen.queryByRole("list", { name: /Has your words/ })).toBeNull();
});

test("with no match at all it says meaning was looked at too", async () => {
  open(found());
  type("Words to find", "lighthouse");

  expect(await screen.findByText(/none is close in meaning/)).toBeDefined();
});

test("when meaning search is off it says the matches are by words", async () => {
  open(ok({ notes: [MATCH], meaning: "unavailable" }));
  type("Words to find", "water");

  expect(await screen.findByText(OFF)).toBeDefined();
  expect(group(/Has your words/).getByRole("link")).toBeDefined();
});

test("when exact words are asked for it says nothing about meaning", async () => {
  open(ok({ notes: [], meaning: "not_used" }));
  type("Words to find", '"water"');

  expect(await screen.findByText(/these exact words/)).toBeDefined();
  expect(screen.queryByText(OFF)).toBeNull();
  expect(screen.queryByText(/close in meaning/)).toBeNull();
});
