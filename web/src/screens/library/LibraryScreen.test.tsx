import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { client } from "../../api/generated/client.gen";
import { placeAt } from "../../shared/libraryAddress";
import { fakeApi } from "../../test/fakeApi";
import { LibraryScreen } from "./LibraryScreen";

const RESEARCH = { id: "c1", name: "City research" };
const WATER = { id: "t1", name: "water" };
const BOOK = { id: "b1", name: "Book", fields: [] };

afterEach(cleanup);

function ok(body: unknown) {
  return { status: 200, body };
}

function open(hash: string) {
  const place = placeAt(hash);
  if (place === null) {
    throw new Error(`${hash} is not in the Library`);
  }
  render(<LibraryScreen place={place} />);
}

function type(label: string, words: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value: words } });
}

test.each([
  ["#library", "Loading the Library…"],
  ["#library/types", "Loading your types…"],
])("%s says it is loading", (hash, words) => {
  fakeApi({
    "/collections": "never",
    "/tags": "never",
    "/note-types": "never",
    "/notes": "never",
    "/space-summaries": "never",
  });
  open(hash);

  expect(screen.getByRole("status").textContent).toBe(words);
});

test("when nothing answers it says so, and can try again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = { "/note-types": "down" };
  fakeApi(answers);
  open("#library/types");
  await screen.findByRole("alert");

  answers["/note-types"] = ok([BOOK]);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByRole("heading", { name: "Book" })).toBeDefined();
});

test("with no types it says what a type is for", async () => {
  fakeApi({ "/note-types": ok([]) });
  open("#library/types");

  expect(await screen.findByText(/No types yet/)).toBeDefined();
});

test("a new type is listed, then gets a field with choices", async () => {
  const field = { id: "f1", name: "Shelf", kind: "choice", choices: ["Read"] };
  const sent = fakeApi({
    "GET /note-types": ok([]),
    "POST /note-types": { status: 201, body: BOOK },
    "/note-types/b1/fields": {
      status: 201,
      body: { ...BOOK, fields: [field] },
    },
  });
  open("#library/types");

  fireEvent.click(await screen.findByRole("button", { name: "New type" }));
  type("Name", "Book");
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  fireEvent.click(
    await screen.findByRole("button", { name: "Add a field to Book" }),
  );
  type("Name", "Shelf");
  type("Kind", "choice");
  type("Choices, separated by commas", "Read, , Read");
  fireEvent.click(screen.getByRole("button", { name: "Add" }));

  const fields = await screen.findByRole("list", { name: "Fields of Book" });
  await within(fields).findByText("Shelf");
  expect(sent.at(-1)?.body).toContain('"choices":["Read"]');
});

test("a name already taken is said, and the form stays", async () => {
  fakeApi({
    "GET /note-types": ok([BOOK]),
    "POST /note-types": { status: 409 },
  });
  open("#library/types");

  fireEvent.click(await screen.findByRole("button", { name: "New type" }));
  type("Name", "Book");
  fireEvent.click(screen.getByRole("button", { name: "Create" }));

  expect((await screen.findByRole("alert")).textContent).toBe(
    "You already have a type with this name.",
  );
});

const NOTE = {
  id: "n1",
  name: "Rivers",
  preview: "Most cities began by water.",
  type_name: "Book",
  labels: ["cities", "water"],
  spaces: [],
  edited_at: new Date().toISOString(),
};

function page(notes: unknown[], next: string | null = null) {
  return ok({ notes, next });
}

test("a type can be renamed, and deleted after a warning", async () => {
  const calls = fakeApi({
    "GET /note-types": ok([BOOK]),
    "PATCH /note-types/b1": ok({ ...BOOK, name: "Novel" }),
    "DELETE /note-types/b1": { status: 204 },
  });
  open("#library/types");

  fireEvent.click(
    await screen.findByRole("button", { name: `Rename ${BOOK.name}` }),
  );
  type("Name", "Novel");
  fireEvent.click(screen.getByRole("button", { name: "Rename" }));
  fireEvent.click(await screen.findByRole("button", { name: "Delete Novel" }));

  expect(screen.getByRole("alertdialog").textContent).toContain(
    "Its notes are kept",
  );
  expect(calls.map((call) => call.method)).not.toContain("DELETE");
  fireEvent.click(screen.getByRole("button", { name: "Delete type" }));

  expect(await screen.findByText(/No types yet/)).toBeDefined();
});

/** The API with one topic, one label and one type, and no spaces. */
function library(notes: ReturnType<typeof ok> | "down") {
  const answers: Parameters<typeof fakeApi>[0] = {
    "/space-summaries": ok([]),
    "/collections": ok([RESEARCH]),
    "/tags": ok([WATER]),
    "/note-types": ok([BOOK]),
    "/notes": notes,
  };
  return { answers, sent: fakeApi(answers) };
}

test("every note is listed with its line, type, labels and last edit", async () => {
  library(page([NOTE, { ...NOTE, id: "n2", name: "", type_name: null }]));
  open("#library");

  const notes = await screen.findByRole("list", { name: "Notes" });
  const [first, second] = within(notes).getAllByRole("listitem");

  expect(first?.textContent).toBe(
    "RiversMost cities began by water.Book · #cities #water · just now",
  );
  expect(second?.textContent).toContain("Untitled");
  expect(second?.textContent).toContain("No type");
});

test("choosing a type, label, collection and order asks for those notes", async () => {
  library(page([NOTE]));
  const asked: string[] = [];
  client.interceptors.request.use((request) => {
    asked.push(new URL(request.url).search);
    return request;
  });
  open("#library?collection=c1&label=t1&type=none&order=title");

  await screen.findByRole("list", { name: "Notes" });

  expect(asked).toContain("?collection=c1&label=t1&type=none&order=title");
});

test("the next page is added, and takes the keyboard", async () => {
  const { answers, sent } = library(page([NOTE], "after-rivers"));
  open("#library");
  const more = await screen.findByRole("button", { name: "Show more notes" });

  answers["/notes"] = "down";
  fireEvent.click(more);
  await screen.findByRole("alert");
  answers["/notes"] = page([{ ...NOTE, id: "n2", name: "Markets" }]);
  fireEvent.click(more);

  const added = await screen.findByRole("link", { name: "Markets" });
  // The row is drawn first, and takes the keyboard a moment later.
  await waitFor(() => {
    expect(document.activeElement).toBe(added);
  });
  expect(screen.getByRole("link", { name: "Rivers" })).toBeDefined();
  expect(screen.queryByRole("button", { name: "Show more notes" })).toBeNull();
  expect(sent.filter(({ path }) => path === "/notes")).toHaveLength(3);
});

test("a list that did not open can be tried again", async () => {
  const { answers } = library("down");
  open("#library");
  await screen.findByRole("alert");

  answers["/notes"] = page([NOTE]);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByRole("link", { name: "Rivers" })).toBeDefined();
});

test.each([
  ["#library", "No notes yet"],
  ["#library?collection=c1", "No notes have this topic"],
  ["#library?label=t1", "Nothing matches"],
])("with nothing to show at %s it says %s", async (hash, words) => {
  library(page([]));
  open(hash);

  expect(await screen.findByText(new RegExp(words))).toBeDefined();
});
