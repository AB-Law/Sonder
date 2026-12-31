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

import { matching } from "../../test/browser";
import { fakeApi } from "../../test/fakeApi";
import { NoteScreen } from "./NoteScreen";

const NOTE = "11111111-1111-4111-8111-111111111111";
const PATH = `/notes/${NOTE}`;
const LINKS = `${PATH}/links`;
const BACKLINKS = `${PATH}/backlinks`;
const MAP = `${PATH}/map`;

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  window.history.pushState(null, "", "/");
});

function ok(body: unknown) {
  return { status: 200, body };
}

const PARAGRAPH = {
  type: "paragraph",
  attrs: { id: "33333333-3333-4333-8333-333333333333" },
  content: [{ type: "text", text: "Rivers" }],
};

function api(extra: Parameters<typeof fakeApi>[0] = {}) {
  const content = { type: "doc", content: [PARAGRAPH] };
  const answers: Parameters<typeof fakeApi>[0] = {
    [PATH]: ok({
      version: { id: NOTE, content },
      paragraphs: [{ id: "p1", text: "Rivers" }],
    }),
    [`${PATH}/versions`]: ok({ version: {}, unseen: null }),
    [`GET ${LINKS}`]: ok([]),
    [BACKLINKS]: ok([]),
    [MAP]: ok([]),
    ...extra,
  };
  return { answers, sent: fakeApi(answers) };
}

function isEditor(value: unknown): value is Editor {
  return typeof value === "object" && value !== null && "commands" in value;
}

async function open() {
  window.history.pushState(null, "", PATH);
  render(<NoteScreen address={{ id: NOTE, fresh: false }} />);
  const text = await screen.findByRole("textbox", { name: "Note text" });
  const editor: unknown = Reflect.get(text, "editor");
  if (!isEditor(editor)) {
    throw new Error("no editor");
  }
  return { text, editor };
}

function press(name: string) {
  fireEvent.click(screen.getByRole("button", { name }));
}

function pressed(name: string): string | null {
  return screen.getByRole("button", { name }).getAttribute("aria-pressed");
}

function map() {
  return screen.queryByRole("region", { name: "Map of this note" });
}

test("switching views loses neither unsaved text nor the cursor", async () => {
  const { sent } = api();
  const { text, editor } = await open();
  act(() => {
    editor.commands.focus("end");
    editor.commands.insertContent(" run");
    editor.commands.setTextSelection(3);
  });

  press("Map");
  expect(window.location.hash).toBe("#map");
  expect(pressed("Map")).toBe("true");
  press("Split");
  press("Write");

  expect(window.location.hash).toBe("");
  expect(map()).toBeNull();
  expect(screen.getByRole("textbox", { name: "Note text" })).toBe(text);
  expect(text.textContent).toBe("Rivers run");
  expect(editor.state.selection.from).toBe(3);
  // The map is read from what was written, so the text is sent at once.
  await vi.waitFor(() => {
    expect(sent.some(({ path }) => path === `${PATH}/versions`)).toBe(true);
  });
});

test("split shows the text and its map, and closes Details", async () => {
  api();
  await open();
  press("Details");

  press("Split");

  expect(screen.queryByRole("complementary", { name: "Details" })).toBeNull();
  expect(screen.getByRole("textbox", { name: "Note text" })).toBeDefined();
  expect(await screen.findByText(/Nothing is linked to or from/)).toBeDefined();
});

test("a wide screen opens a note with Details showing", async () => {
  matching.add("(min-width: 1001px)");
  api();
  await open();

  expect(screen.getByRole("complementary", { name: "Details" })).toBeDefined();
});

test("a note opened in Split starts with Details closed", async () => {
  matching.add("(min-width: 1001px)");
  api();
  window.history.pushState(null, "", `${PATH}#split`);
  render(<NoteScreen address={{ id: NOTE, fresh: false }} />);
  await screen.findByRole("textbox", { name: "Note text" });

  expect(screen.queryByRole("complementary", { name: "Details" })).toBeNull();
});

test("the map says it is loading", async () => {
  api({ [MAP]: "never" });
  await open();

  press("Map");

  expect(await screen.findByText("Loading the map…")).toBeDefined();
});

test("a map that did not open can be tried again", async () => {
  const { answers } = api({ [MAP]: "down" });
  await open();
  press("Map");
  await screen.findByText(/The map did not open/);

  answers[MAP] = ok([]);
  const shown = map();
  if (!shown) {
    throw new Error("no map");
  }
  // The labels beside the text have their own "Try again".
  fireEvent.click(within(shown).getByRole("button", { name: "Try again" }));

  expect(await screen.findByText(/Nothing is linked to or from/)).toBeDefined();
});

test("beside the text, the map follows what is saved", async () => {
  const { answers } = api();
  const { editor } = await open();
  press("Split");
  await screen.findByText(/Nothing is linked to or from/);

  const link = {
    id: "l1",
    from_note_id: NOTE,
    to_note_id: "n2",
    kind: "relates_to",
    passage_id: null,
  };
  answers[`GET ${LINKS}`] = ok([{ link, target_name: "Weir" }]);
  act(() => {
    editor.commands.focus("end");
    editor.commands.insertContent(" run");
  });

  expect(
    await screen.findByRole("button", { name: "Weir" }, { timeout: 3000 }),
  ).toBeDefined();
});

test("a narrow screen has no Split, and shows writing for it", async () => {
  const list = window.matchMedia("(max-width: 720px)");
  Object.defineProperty(list, "matches", { value: true });
  vi.spyOn(window, "matchMedia").mockReturnValue(list);
  api();
  await open();
  act(() => {
    window.history.pushState(null, "", `${PATH}#split`);
    window.dispatchEvent(new PopStateEvent("popstate"));
  });

  expect(screen.queryByRole("button", { name: "Split" })).toBeNull();
  expect(pressed("Write")).toBe("true");
  expect(map()).toBeNull();
});
