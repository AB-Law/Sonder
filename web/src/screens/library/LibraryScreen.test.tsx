import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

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

test("nothing is listed until something is chosen", async () => {
  fakeApi({ "/collections": ok([RESEARCH]), "/tags": ok([WATER]) });
  open("#library");

  expect(await screen.findByText(/Choose a collection/)).toBeDefined();
});

test("an empty collection says how to fill it", async () => {
  fakeApi({
    "/collections": ok([RESEARCH]),
    "/tags": ok([]),
    "/collections/c1/notes": ok([]),
  });
  open("#library?collection=c1");

  expect(await screen.findByText(/No notes here yet/)).toBeDefined();
});

test("a collection and a label list the notes in both", async () => {
  fakeApi({
    "/collections": ok([RESEARCH]),
    "/tags": ok([WATER]),
    "/collections/c1/notes": ok([
      { id: "n1", name: "Rivers" },
      { id: "n2", name: "Markets" },
    ]),
    "/tags/t1/notes": ok([{ id: "n1", name: "Rivers" }]),
  });
  open("#library?collection=c1&label=t1");

  const notes = await screen.findByRole("list", { name: "Notes" });
  expect(within(notes).getByRole("link").textContent).toBe("Rivers");
});
