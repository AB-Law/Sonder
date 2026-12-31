import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../../test/fakeApi";
import { NoteMap } from "./NoteMap";

const NOTE = "/notes/n1";
const LINKS = "/notes/n1/links";
const BACK = "/notes/n1/backlinks";
const MAP = "/notes/n1/map";

afterEach(cleanup);

function ok(body: unknown) {
  return { status: 200, body };
}

function link(
  id: string,
  to: string,
  name: string | null,
  passage_id: string | null = null,
) {
  return {
    link: {
      id,
      from_note_id: "n1",
      to_note_id: to,
      kind: "relates_to",
      passage_id,
      origin: "you",
    },
    target_name: name,
  };
}

const STORED = {
  [NOTE]: ok({ paragraphs: [{ id: "p1", text: "Why cities" }] }),
  [LINKS]: ok([link("l1", "n2", "Rivers")]),
  [BACK]: ok([]),
  [MAP]: ok([{ note_id: "n2", x: 100, y: 40 }]),
};

async function open(answers: Parameters<typeof fakeApi>[0] = {}) {
  const sent = fakeApi({ ...STORED, ...answers });
  render(<NoteMap noteId="n1" />);
  await screen.findByRole("button", { name: "List" });
  return sent;
}

function pickRow(words: string) {
  fireEvent.click(screen.getByRole("button", { name: words }));
}

function changes(sent: ReturnType<typeof fakeApi>) {
  return sent.filter(({ method }) => method !== "GET");
}

test("it says it is loading", () => {
  fakeApi({
    [NOTE]: "never",
    [LINKS]: "never",
    [BACK]: "never",
    [MAP]: "never",
  });
  render(<NoteMap noteId="n1" />);

  expect(screen.getByRole("status").textContent).toBe("Loading the map…");
});

test("when nothing answers it says so, and can try again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {};
  fakeApi(answers);
  render(<NoteMap noteId="n1" />);
  await screen.findByRole("alert");

  Object.assign(answers, STORED);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByRole("button", { name: "Rivers" })).toBeDefined();
});

test("a note not stored yet asks for some writing first", async () => {
  const missing = { status: 404 };
  fakeApi({
    [NOTE]: missing,
    [LINKS]: missing,
    [BACK]: missing,
    [MAP]: missing,
  });
  render(<NoteMap noteId="n1" />);

  expect(await screen.findByText(/Write something first/)).toBeDefined();
});

test("a note with no links shows its own box and says so", async () => {
  await open({ [LINKS]: ok([]) });

  expect(screen.getByRole("button", { name: "Why cities" })).toBeDefined();
  expect(
    screen.getByText("Nothing is linked to or from this note yet."),
  ).toBeDefined();
});

test("a box is moved with the arrow keys and saved", async () => {
  const sent = await open({ "PUT /notes/n1/map/n2": ok({}) });

  fireEvent.keyDown(screen.getByRole("button", { name: "Rivers" }), {
    key: "ArrowRight",
  });

  await screen.findByText("Saved");
  expect(changes(sent).map(({ body }) => body)).toEqual(['{"x":120,"y":40}']);
});

test("a dragged box is saved once, where it was dropped", async () => {
  const sent = await open({ "PUT /notes/n1/map/n2": ok({}) });
  const pointer = { pointerId: 1, button: 0 };

  fireEvent.pointerDown(screen.getByRole("button", { name: "Rivers" }), {
    ...pointer,
    clientX: 10,
    clientY: 10,
  });
  fireEvent.pointerMove(window, { ...pointer, clientX: 30, clientY: 15 });
  fireEvent.pointerUp(window, { ...pointer, clientX: 50, clientY: 20 });

  await screen.findByText("Saved");
  expect(changes(sent).map(({ body }) => body)).toEqual(['{"x":140,"y":50}']);
});

test("a move that was not saved is said", async () => {
  await open({ "PUT /notes/n1/map/n2": "down" });

  fireEvent.keyDown(screen.getByRole("button", { name: "Rivers" }), {
    key: "ArrowUp",
  });

  await screen.findByText("That was not saved. Try again.");
});

test("a link is renamed from its name on the line", async () => {
  const sent = await open({ "PATCH /links/l1": ok({}) });

  const name = screen.getByRole("button", { name: /relates to Rivers/ });
  fireEvent.click(name);
  fireEvent.change(
    screen.getByRole("combobox", { name: /relates to Rivers/ }),
    {
      target: { value: "causes" },
    },
  );

  await screen.findByText("Saved");
  expect(changes(sent)[0]?.body).toBe('{"kind":"causes"}');
  expect(screen.getByRole("button", { name: /causes Rivers/ })).toBeDefined();
});

test("a link is removed in the list view", async () => {
  const sent = await open({ "DELETE /links/l1": { status: 204 } });

  fireEvent.click(screen.getByRole("button", { name: "List" }));
  pickRow("Why cities relates to Rivers");
  fireEvent.click(
    screen.getByRole("button", { name: "Remove link to Rivers" }),
  );

  await waitFor(() => {
    expect(screen.queryByRole("button", { name: /to Rivers/ })).toBeNull();
  });
  expect(changes(sent)[0]?.path).toBe("/links/l1");
  expect(document.activeElement?.textContent).toBe("List");
});

test("a deleted note is shown, and its place is not saved", async () => {
  const sent = await open({ [LINKS]: ok([link("l1", "n2", null)]) });

  fireEvent.keyDown(screen.getByRole("button", { name: "Deleted note" }), {
    key: "ArrowDown",
  });

  expect(changes(sent)).toEqual([]);
});

const FIND = "POST /notes/find-by-name";

function found(...names: [string, string][]) {
  const notes = names.map(([id, name]) => ({ id, name, type_name: null }));
  return ok({ notes, next: null });
}

function made(to: string, name: string) {
  return { status: 201, body: link("l2", to, name).link };
}

function type(words: string) {
  fireEvent.change(screen.getByRole("combobox", { name: /Note to add/ }), {
    target: { value: words },
  });
}

test("a note found by name is linked, saying what was chosen", async () => {
  const sent = await open({
    [FIND]: found(["n3", "Markets"]),
    "POST /links": made("n3", "Markets"),
  });

  type("mark");
  fireEvent.click(await screen.findByRole("option", { name: /Markets/ }));

  expect(await screen.findByRole("button", { name: "Markets" })).toBeDefined();
  const link = sent.find(({ path }) => path === "/links");
  expect(link?.body).toContain('"to_note_id":"n3"');
  expect(link?.body).not.toContain("passage_id");
});

test("a real life note found from a separate space is linked as based on", async () => {
  const real = [{ id: "n3", name: "Ashoka", type_name: null }];
  const sent = await open({
    [FIND]: ok({ notes: [], next: null, world_id: "s1", real_life: real }),
    "POST /links": made("n3", "Ashoka"),
  });

  type("Ashoka");
  fireEvent.click(await screen.findByRole("option", { name: /Based on/ }));

  expect(await screen.findByRole("button", { name: "Ashoka" })).toBeDefined();
  const link = sent.find(({ path }) => path === "/links");
  expect(link?.body).toContain('"kind":"based_on"');
});

test("a new note is created from its name and linked", async () => {
  const sent = await open({
    [FIND]: found(),
    "POST /notes": { status: 201, body: {} },
    "POST /links": made("n9", "Canals"),
  });

  type("Canals");
  await screen.findByRole("option", { name: /Canals/ });
  fireEvent.submit(screen.getByRole("combobox", { name: /Note to add/ }));

  expect(await screen.findByRole("button", { name: "Canals" })).toBeDefined();
  expect(sent.some(({ path }) => path === "/notes")).toBe(true);
});

test("a link already on the map is not made again", async () => {
  const sent = await open({ [FIND]: found(["n2", "Rivers"]) });

  type("Rivers");
  fireEvent.click(await screen.findByRole("option", { name: /Rivers/ }));

  await screen.findByText("That link is already on the map.");
  expect(sent.some(({ path }) => path === "/links")).toBe(false);
});

test("a search that fails is said, and can be tried again", async () => {
  await open({ [FIND]: "down" });

  type("x");

  await screen.findByText("Notes could not be read");
  expect(screen.getByRole("option", { name: "Try again" })).toBeDefined();
});

test("a link made in the text is not removed from the map", async () => {
  const inText = link("l1", "n2", "Rivers", "p1");
  await open({ [LINKS]: ok([inText]) });

  fireEvent.click(screen.getByRole("button", { name: "List" }));
  pickRow("Why cities relates to Rivers");

  expect(screen.getByText(/remove it there/)).toBeDefined();
  expect(screen.queryByRole("button", { name: /Remove link/ })).toBeNull();
});
