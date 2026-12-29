import type { Editor } from "@tiptap/core";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import * as spaceApi from "../../shared/spaceApi";
import { fakeApi, type Sent } from "../../test/fakeApi";
import { NoteScreen } from "./NoteScreen";

const NOTE = "11111111-1111-4111-8111-111111111111";
const MAP = "55555555-5555-4555-8555-555555555555";
const PARAGRAPH = "33333333-3333-4333-8333-333333333333";
const PATH = `/notes/${NOTE}`;
const FIND = "/notes/find-by-name";
const LINKS = `${PATH}/links`;

afterEach(() => {
  cleanup();
  window.history.pushState(null, "", "/");
});

function found(...names: [string, string][]) {
  const notes = names.map(([id, name]) => ({
    id,
    name,
    preview: "",
    type_name: null,
    labels: [],
    edited_at: "2026-12-28T00:00:00Z",
  }));
  return { status: 200, body: { notes, next: null } };
}

function stored(...words: unknown[]) {
  const paragraph = {
    type: "paragraph",
    attrs: { id: PARAGRAPH },
    content: words,
  };
  const content = { type: "doc", content: [paragraph] };
  return {
    status: 200,
    body: { version: { id: NOTE, content }, paragraphs: [] },
  };
}

function words(text: string) {
  return { type: "text", text };
}

const MENTION = { type: "noteLink", attrs: { noteId: MAP, name: "Old map" } };

function api(extra: Parameters<typeof fakeApi>[0] = {}) {
  const answers: Parameters<typeof fakeApi>[0] = {
    [PATH]: stored(words("See ")),
    [FIND]: found([MAP, "Old map"], [NOTE, "This note"]),
    [`${PATH}/versions`]: { status: 200, body: { version: {}, unseen: null } },
    [`GET ${LINKS}`]: { status: 200, body: [] },
    "POST /links": { status: 201, body: {} },
    ...extra,
  };
  return { answers, sent: fakeApi(answers) };
}

function isEditor(value: unknown): value is Editor {
  return typeof value === "object" && value !== null && "commands" in value;
}

/** Opens the note with the cursor at the end of its text. */
async function open() {
  render(<NoteScreen address={{ id: NOTE, fresh: false }} />);
  const text = await screen.findByRole("textbox", { name: "Note text" });
  const editor: unknown = Reflect.get(text, "editor");
  if (!isEditor(editor)) {
    throw new Error("no editor");
  }
  act(() => {
    editor.commands.focus("end");
  });
  const type = (typed: string) => {
    act(() => {
      editor.commands.insertContent(typed);
    });
  };
  const press = (key: string, init: KeyboardEventInit = {}) => {
    fireEvent.keyDown(text, { key, ...init });
  };
  return { text, type, press };
}

function posted(sent: Sent[], path: string): unknown[] {
  return sent
    .filter((one) => one.method === "POST" && one.path === path)
    .map((one): unknown => JSON.parse(one.body));
}

/** The picker's rows. The toolbar's lists have options of their own. */
function rows(): HTMLElement[] {
  const list = screen.queryByRole("listbox", { name: "Notes to link" });
  return list ? within(list).queryAllByRole("option") : [];
}

function options(): string[] {
  return rows().map((row) => row.textContent);
}

test("it says it is looking until the notes arrive", async () => {
  api({ [FIND]: "never" });
  const { type } = await open();

  type("@");

  expect(await screen.findByText("Looking for notes")).toBeDefined();
  expect(options()).toEqual([]);
});

test("Enter links the chosen note, and the link is stored", async () => {
  const { sent } = api();
  const { text, type, press } = await open();

  type("@old");
  await screen.findByRole("option", { name: /Old map/ });
  // The open note is never offered.
  expect(options()).toEqual(["Old mapNote", "oldCreate a new note"]);
  expect(text.getAttribute("aria-activedescendant")).toBe(rows()[0]?.id);
  press("Enter");

  expect(await screen.findByRole("link", { name: "Old map" })).toBeDefined();
  expect(options()).toEqual([]);
  expect(text.hasAttribute("aria-activedescendant")).toBe(false);
  await vi.waitFor(
    () => {
      expect(posted(sent, "/links")).toMatchObject([
        { from_note_id: NOTE, to_note_id: MAP, passage_id: PARAGRAPH },
      ]);
    },
    { timeout: 3000 },
  );
});

test("the arrows choose a row, and Escape closes the list", async () => {
  api();
  const { type, press } = await open();
  type("@old");
  await screen.findByRole("option", { name: /Old map/ });

  press("ArrowUp");
  expect(rows()[1]?.getAttribute("aria-selected")).toBe("true");
  press("Escape");

  expect(options()).toEqual([]);
});

test("an email address asks for nothing", async () => {
  const { sent } = api();
  const { type } = await open();

  type("sam@example.com");

  expect(options()).toEqual([]);
  expect(posted(sent, FIND)).toEqual([]);
});

test("with no note of that name it offers to create one", async () => {
  const { sent } = api({ [FIND]: found(), "POST /notes": { status: 201 } });
  const { type, press } = await open();

  type("@Weir");
  expect(await screen.findByText("No note has that name")).toBeDefined();
  // A 201 needs a body for the client to read it as stored.
  press("Enter");

  expect(await screen.findByRole("link", { name: "Weir" })).toBeDefined();
  expect(posted(sent, "/notes")).toHaveLength(1);
});

test("a note that cannot be created is said, and the words stay", async () => {
  api({ [FIND]: found(), "POST /notes": "down" });
  const { text, type, press } = await open();
  type("@Weir");
  await screen.findByRole("option", { name: /Weir/ });

  press("Enter");

  expect(await screen.findByText(/was not created/)).toBeDefined();
  expect(text.textContent).toContain("@Weir");
});

test("when notes cannot be read, it can try again", async () => {
  const { answers } = api({ [FIND]: "down" });
  const { type, press } = await open();
  type("@");
  await screen.findByRole("option", { name: "Try again" });

  answers[FIND] = found([MAP, "Old map"]);
  press("Enter");

  expect(await screen.findByRole("option", { name: /Old map/ })).toBeDefined();
});

function linked(name: string | null) {
  const link = {
    id: "66666666-6666-4666-8666-666666666666",
    to_note_id: MAP,
    passage_id: PARAGRAPH,
    kind: "causes",
  };
  return { status: 200, body: [{ link, target_name: name }] };
}

test("a link shows the note's name as it is now, and opens it", async () => {
  const { sent } = api({
    [PATH]: stored(MENTION),
    [`GET ${LINKS}`]: linked("Survey map"),
  });
  const { press } = await open();

  const link = await screen.findByRole("link", { name: "Survey map" });
  // Nothing about the link is out of step, so nothing is written.
  expect(posted(sent, "/links")).toEqual([]);
  press("Enter", { altKey: true });
  expect(window.location.pathname).toBe(`/notes/${MAP}`);
  expect(link.getAttribute("href")).toBe(`/notes/${MAP}`);
});

test("a link to a removed note says so and keeps the words", async () => {
  api({ [PATH]: stored(MENTION), [`GET ${LINKS}`]: linked(null) });
  await open();

  expect(await screen.findByText("(deleted)")).toBeDefined();
  expect(screen.queryByRole("link", { name: "Old map" })).toBeNull();
});

test("Enter never links a note that no longer fits what is typed", async () => {
  api();
  const { text, type, press } = await open();
  type("@old");
  await screen.findByRole("option", { name: /Old map/ });

  // Typed on, before the list has been read again.
  type("er");

  expect(options()).toEqual([]);
  press("Enter");
  expect(text.querySelector("a")).toBeNull();
});

const STORY = "77777777-7777-4777-8777-777777777777";
const REAL = "88888888-8888-4888-8888-888888888888";

/** The answer in a separate space: its own notes, then real life ones. */
function inStory(own: [string, string][], real: [string, string][]) {
  const answer = found(...own);
  const real_life = found(...real).body.notes;
  return { ...answer, body: { ...answer.body, world_id: STORY, real_life } };
}

test("from a separate space, a real life note is offered last, as based on", async () => {
  api({ [FIND]: inStory([], [[REAL, "Ashoka"]]) });
  const { type, press } = await open();

  type("@Ashoka");
  await screen.findByRole("option", { name: /Based on/ });
  expect(options()).toEqual([
    "AshokaCreate a new note",
    "AshokaBased on · real life note",
  ]);
  press("ArrowDown");
  press("Enter");

  expect(await screen.findByRole("link", { name: "Ashoka" })).toBeDefined();
});

test("a note created in a separate space is put in it", async () => {
  const { sent } = api({
    [FIND]: inStory([], []),
    "POST /notes": { status: 201 },
  });
  const added = vi.spyOn(spaceApi, "addToSpace").mockResolvedValue("done");
  const { type, press } = await open();
  type("@Maya");
  await screen.findByRole("option", { name: /Create a new note/ });

  press("Enter");

  await screen.findByRole("link", { name: "Maya" });
  const noteId = added.mock.calls[0]?.[1];
  expect(added).toHaveBeenCalledWith(STORY, noteId, false);
  expect(posted(sent, "/notes")).toMatchObject([{ note_id: noteId }]);
});
