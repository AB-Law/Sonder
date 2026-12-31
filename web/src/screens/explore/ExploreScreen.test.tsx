import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { ExploreScreen } from "./ExploreScreen";

const NEAR = "/notes/n1/near";
const TYPES = "/note-types";

afterEach(cleanup);

function note(id: string, name: string, steps: number, type_name = "Idea") {
  return { id, name, type_name, tags: [], steps };
}

function link(
  id: string,
  from: string,
  to: string,
  more: Record<string, unknown> = {},
) {
  return {
    id,
    from_note_id: from,
    to_note_id: to,
    kind: "causes",
    origin: "you",
    passage_id: null,
    passage_text: null,
    ...more,
  };
}

function near(more: Record<string, unknown> = {}) {
  return {
    status: 200,
    body: {
      notes: [
        note("n1", "Rivers", 0),
        note("n2", "Floods", 1, "Place"),
        note("n3", "Maps", 1, "Book"),
      ],
      links: [
        link("l1", "n1", "n2", {
          passage_id: "p1",
          passage_text: "First. Rain brings Floods to town. Last.",
        }),
        link("l2", "n3", "n1", { origin: "ai" }),
      ],
      total: 2,
      next: null,
      ...more,
    },
  };
}

function open(answer: Parameters<typeof fakeApi>[0][string] = near()) {
  const answers: Parameters<typeof fakeApi>[0] = {
    [NEAR]: answer,
    [TYPES]: { status: 200, body: [] },
  };
  const sent = fakeApi(answers);
  render(<ExploreScreen noteId="n1" />);
  return { sent, answers };
}

function press(name: string | RegExp) {
  fireEvent.click(screen.getByRole("button", { name }));
}

test("it says it is loading", () => {
  open("never");

  expect(screen.getByRole("status").textContent).toBe("Loading the graph…");
});

test("when nothing answers it says so, and can try again", async () => {
  const { answers } = open("down");
  await screen.findByRole("alert");

  answers[NEAR] = near();
  press("Try again");

  expect(
    await screen.findByRole("button", { name: "Floods, Place" }),
  ).toBeDefined();
});

test("a note with no links has nothing to explore", async () => {
  open(near({ notes: [note("n1", "Rivers", 0)], links: [], total: 0 }));

  expect(await screen.findByText("Nothing to explore yet")).toBeDefined();
});

test("a note that is not there is said", async () => {
  open({ status: 404 });

  expect(await screen.findByText("There is no such note")).toBeDefined();
});

test("your link opens its sentence, and Escape closes it", async () => {
  open();
  const words = await screen.findByRole("button", {
    name: "Rivers causes Floods, your link",
  });
  fireEvent.click(words);

  const panel = screen.getByRole("complementary", { name: "Selected" });
  expect(within(panel).getByText("You made this link.")).toBeDefined();
  expect(panel.querySelector("blockquote")?.textContent).toBe(
    "“Rain brings Floods to town.”",
  );

  fireEvent.keyDown(panel, { key: "Escape" });
  expect(screen.queryByRole("complementary")).toBeNull();
});

test("AI's link with no sentence says so", async () => {
  open();
  fireEvent.click(
    await screen.findByRole("button", {
      name: "Maps causes Rivers, AI's link",
    }),
  );

  expect(screen.getByText(/AI made this link/)).toBeDefined();
  expect(screen.getByText(/It has no sentence/)).toBeDefined();
});

test("L lists the same notes and links", async () => {
  open();
  const dot = await screen.findByRole("button", { name: "Floods, Place" });
  fireEvent.keyDown(dot, { key: "l" });

  const list = screen.getByRole("list", { name: "Notes and links" });
  expect(within(list).getAllByRole("button")).toHaveLength(5);
});

test("the next notes are asked for where the last ones stopped", async () => {
  const { sent } = open(near({ total: 700, next: 499 }));
  await screen.findByRole("button", { name: "Show the next ones" });
  press("Show the next ones");

  await screen.findByRole("button", { name: "Back to the closest" });
  expect(sent.filter(({ path }) => path === NEAR)).toHaveLength(2);
});
