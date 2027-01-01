import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../../test/fakeApi";
import { EverythingScreen } from "./EverythingScreen";

const GROUPS = "/graph/clusters";
const ONE = "/graph/clusters/a1";
const FIND = "/graph/clusters/find";

afterEach(cleanup);

function group(
  id: string,
  name: string | null,
  count: number,
  kind = "linked",
) {
  return { id, name, count, kind };
}

function groups(more: Record<string, unknown> = {}) {
  return {
    status: 200,
    body: {
      groups: [
        group("a1", "Rivers", 2),
        group("s1", "Harbour", 5, "separate"),
        group("unlinked", null, 7, "unlinked"),
      ],
      links: [
        {
          from_group_id: "a1",
          to_group_id: "unlinked",
          count: 3,
          ai_only: false,
        },
      ],
      total: 3,
      notes_total: 14,
      next: null,
      ...more,
    },
  };
}

function note(id: string, name: string) {
  return { id, name, type_name: "Idea", tags: [] };
}

const opened = {
  status: 200,
  body: {
    group: group("a1", "Rivers", 2),
    notes: [note("a1", "Rivers"), note("n2", "Floods")],
    links: [
      {
        id: "l1",
        from_note_id: "a1",
        to_note_id: "n2",
        kind: "causes",
        origin: "you",
        passage_id: null,
        passage_text: null,
      },
    ],
    outward: [
      { note_id: "n2", group_id: "unlinked", count: 1, ai_only: false },
    ],
    next: null,
  },
};

function open(answer: Parameters<typeof fakeApi>[0][string] = groups()) {
  const answers: Parameters<typeof fakeApi>[0] = {
    [GROUPS]: answer,
    [ONE]: opened,
    "/note-types": { status: 200, body: [] },
    "/tags": { status: 200, body: [{ id: "t1", name: "water" }] },
  };
  const sent = fakeApi(answers);
  render(<EverythingScreen />);
  return { sent, answers };
}

function press(name: string | RegExp) {
  fireEvent.click(screen.getByRole("button", { name }));
}

const dot = (name: string) => screen.findByRole("button", { name });
const focused = () => document.activeElement?.getAttribute("aria-label");

test("when nothing answers it says so, and can try again", async () => {
  const { answers } = open("down");
  await screen.findByRole("alert");

  answers[GROUPS] = groups();
  press("Try again");

  expect(await dot("Rivers, 2 notes")).toBeDefined();
});

test("with no notes there is nothing to explore", async () => {
  open(groups({ groups: [], links: [], total: 0, notes_total: 0 }));

  expect(await screen.findByText("Nothing to explore yet")).toBeDefined();
});

test("with no links it says so", async () => {
  open(
    groups({
      groups: [group("unlinked", null, 7, "unlinked")],
      links: [],
      total: 1,
    }),
  );

  expect(await screen.findByText(/Nothing is linked yet/)).toBeDefined();
  expect(await dot("Not linked yet, 7 notes")).toBeDefined();
});

test("groups are told apart, and the links between them counted", async () => {
  open();

  expect(await dot("Harbour, 5 notes, separate space")).toBeDefined();
  press("Rivers and Not linked yet, 3 links");
  expect(screen.getByRole("complementary").textContent).toContain(
    "Open a group to see each link.",
  );
});

test("a group opens to its notes, and closes again", async () => {
  open();
  fireEvent.click(await dot("Rivers, 2 notes"));

  expect(await dot("Floods, Idea")).toBeDefined();
  expect(focused()).toBe("Rivers, Idea");
  expect(
    screen.getByRole("button", { name: "Floods and Not linked yet, 1 link" }),
  ).toBeDefined();
  expect(screen.queryByRole("button", { name: "Rivers, 2 notes" })).toBeNull();

  press("Close group");

  expect(await dot("Rivers, 2 notes")).toBeDefined();
  expect(focused()).toBe("Rivers, 2 notes");
  expect(screen.queryByRole("button", { name: "Floods, Idea" })).toBeNull();
});

test("the list has the groups, and opens them", async () => {
  open();
  await dot("Rivers, 2 notes");
  press("List");

  const list = screen.getByRole("list", { name: "Notes and links" });
  expect(list.textContent).toContain("5 notes, separate space");
  press("Rivers");

  expect(await screen.findByRole("button", { name: "Floods" })).toBeDefined();
});

test("search opens the group of a note that is not drawn", async () => {
  const { answers } = open();
  answers[FIND] = {
    status: 200,
    body: { note_id: "n2", group_id: "a1", group_after: 0, after: 0 },
  };
  await dot("Rivers, 2 notes");
  const box = screen.getByRole("searchbox", { name: "Find in this graph" });
  fireEvent.change(box, { target: { value: "flood" } });
  fireEvent.submit(box);

  await dot("Floods, Idea");
  expect(focused()).toBe("Floods, Idea");
});

test("filters can leave nothing, and close a group that is gone", async () => {
  const { answers } = open();
  fireEvent.click(await dot("Rivers, 2 notes"));
  await dot("Floods, Idea");
  press("Filters");
  answers[GROUPS] = groups({ groups: [], links: [], total: 0 });
  answers[ONE] = { status: 404 };
  fireEvent.change(screen.getByRole("combobox", { name: "Tag" }), {
    target: { value: "t1" },
  });

  expect(await screen.findByText("Nothing here matches.")).toBeDefined();
  expect(screen.queryByRole("button", { name: "Close group" })).toBeNull();
});

test("there are more groups to see", async () => {
  const { sent } = open(groups({ total: 130, next: 100 }));
  await screen.findByText("Showing 3 of 130 groups, the largest first.");
  press("Show the next ones");

  await screen.findByRole("button", { name: "Back to the largest" });
  expect(sent.filter(({ path }) => path === GROUPS)).toHaveLength(2);
});
