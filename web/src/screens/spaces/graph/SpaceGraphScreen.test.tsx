import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../../test/fakeApi";
import { SpaceGraphScreen } from "./SpaceGraphScreen";

const SPACE = "/spaces/s1";
const GRAPH = "/spaces/s1/graph";
const FIND = "/spaces/s1/graph/find";

afterEach(cleanup);

const space = {
  id: "s1",
  name: "Harbour story",
  template: "story",
  kept_separate: true,
  switches: {},
  blocks: [],
};

function note(id: string, name: string) {
  return { id, name, type_name: "Place", tags: [] };
}

function graph(more: Record<string, unknown> = {}) {
  return {
    status: 200,
    body: {
      notes: [note("n1", "Harbour"), note("n2", "Flood")],
      links: [
        {
          id: "l1",
          from_note_id: "n2",
          to_note_id: "n1",
          kind: "causes",
          origin: "you",
          passage_id: null,
          passage_text: null,
        },
      ],
      total: 2,
      next: null,
      ...more,
    },
  };
}

function open(
  answer: Parameters<typeof fakeApi>[0][string] = graph(),
  more: Parameters<typeof fakeApi>[0] = {},
) {
  const answers: Parameters<typeof fakeApi>[0] = {
    [SPACE]: { status: 200, body: space },
    [GRAPH]: answer,
    "/note-types": { status: 200, body: [] },
    "/tags": { status: 200, body: [] },
    ...more,
  };
  const sent = fakeApi(answers);
  render(<SpaceGraphScreen id="s1" />);
  return { sent, answers };
}

test("a space's notes and links are drawn under its Graph tab", async () => {
  open();
  await screen.findByRole("button", { name: "Flood, Place" });

  const tabs = screen.getByRole("navigation", { name: "Harbour story" });
  expect(
    within(tabs)
      .getByRole("link", { name: "Graph" })
      .getAttribute("aria-current"),
  ).toBe("page");
  // Its timeline is switched off.
  expect(within(tabs).queryByRole("link", { name: "Timeline" })).toBeNull();
  expect(
    screen.getByRole("button", {
      name: "Flood causes Harbour, your link",
    }),
  ).toBeDefined();
});

test("a space with no notes says so", async () => {
  open(graph({ notes: [], links: [], total: 0 }));

  expect(await screen.findByText("Nothing to explore yet")).toBeDefined();
  expect(
    screen.getByRole("link", { name: "Go to the overview" }),
  ).toBeDefined();
});

test("a space that is not there says so", async () => {
  open(graph(), { [SPACE]: { status: 404 } });

  expect(await screen.findByText("There is no such space")).toBeDefined();
});

test("when nothing answers it can try again", async () => {
  const { answers } = open("down");
  await screen.findByRole("alert");

  answers[GRAPH] = graph();
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(
    await screen.findByRole("button", { name: "Flood, Place" }),
  ).toBeDefined();
});

test("a name not drawn is looked for in the space", async () => {
  const { sent, answers } = open(graph({ total: 700, next: 500 }));
  answers[FIND] = { status: 200, body: null };
  await screen.findByRole("button", { name: "Flood, Place" });
  expect(screen.getByText(/Showing 2 of 700 notes/)).toBeDefined();

  const box = screen.getByRole("searchbox", { name: "Find in this graph" });
  fireEvent.change(box, { target: { value: "heron" } });
  fireEvent.submit(box);

  expect(await screen.findByText("Nothing here matches.")).toBeDefined();
  expect(sent.filter(({ path }) => path === FIND)).toHaveLength(1);
});

test("clearing filters that left nothing keeps the bar on screen", async () => {
  const { answers } = open();
  await screen.findByRole("button", { name: "Flood, Place" });
  fireEvent.click(screen.getByRole("button", { name: "Filters" }));
  answers[GRAPH] = graph({ notes: [], links: [], total: 0 });
  fireEvent.change(screen.getByRole("combobox", { name: "Links" }), {
    target: { value: "ai" },
  });
  await screen.findByText("Nothing here matches.");

  answers[GRAPH] = graph();
  const box = screen.getByRole("searchbox", { name: "Find in this graph" });
  fireEvent.click(screen.getByRole("button", { name: "Clear" }));
  // Not the empty space's screen while the notes are read again.
  expect(screen.queryByText("Nothing to explore yet")).toBeNull();
  await screen.findByRole("button", { name: "Flood, Place" });
  expect(screen.getByRole("searchbox", { name: "Find in this graph" })).toBe(
    box,
  );
});
