import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { ExploreScreen } from "../../screens/explore/ExploreScreen";
import { withFinds } from "./finds";
import type { Graph } from "./model";

afterEach(cleanup);

const FINDS = "/graph/finds";

function note(id: string, name: string, steps: number) {
  return { id, name, steps, type_name: null, tags: [] };
}

const join = {
  note_id: "n1",
  passage_id: "p1",
  passage_text: "Ada walks by the river.",
  as_name: "Ada",
};

const found = {
  status: 200,
  body: {
    items: [{ entity_id: "e1", kind: "person", name: "Ada", joins: [join] }],
    total: 1,
  },
};

function open() {
  const answers: Parameters<typeof fakeApi>[0] = {
    "/notes/n1/near": {
      status: 200,
      body: {
        notes: [note("n1", "Rivers", 0), note("n2", "Floods", 1)],
        links: [],
        total: 1,
        next: null,
      },
    },
    [FINDS]: found,
    "/note-types": { status: 200, body: [] },
    "/tags": { status: 200, body: [] },
  };
  const sent = fakeApi(answers);
  render(<ExploreScreen noteId="n1" />);
  return { sent, answers };
}

const dot = () => screen.queryByRole("button", { name: "Ada, found person" });
const theSwitch = () =>
  screen.findByRole("switch", { name: "Show what AI found" });

test("finds are off until asked, and go when switched off", async () => {
  const { sent } = open();
  const shown = await theSwitch();
  expect(shown).toHaveProperty("checked", false);
  expect(sent.filter(({ path }) => path === FINDS)).toHaveLength(0);

  fireEvent.click(shown);
  await screen.findByRole("button", { name: "Ada, found person" });
  expect(sent.find(({ path }) => path === FINDS)?.body).toBe(
    JSON.stringify({ note_ids: ["n1", "n2"], other_dots: 0 }),
  );

  fireEvent.click(shown);
  expect(dot()).toBeNull();
});

test("a find and its sentence can be chosen, and are in the list", async () => {
  open();
  fireEvent.click(await theSwitch());

  fireEvent.click(
    await screen.findByRole("button", { name: "Ada, found person" }),
  );
  const panel = () => screen.getByRole("complementary").textContent;
  expect(panel()).toContain("Found person. It has no note.");
  fireEvent.click(
    screen.getByRole("button", { name: "Ada mentioned in Rivers, AI's link" }),
  );
  expect(panel()).toContain("Ada walks by the river.");

  fireEvent.click(screen.getByRole("button", { name: "List" }));
  const list = screen.getByRole("list", { name: "Notes and links" });
  expect(list.textContent).toContain("found person");
  expect(list.textContent).toContain("mentioned in Rivers");
});

test("showing only your links hides what AI found", async () => {
  open();
  fireEvent.click(await theSwitch());
  await screen.findByRole("button", { name: "Ada, found person" });
  fireEvent.click(screen.getByRole("button", { name: "Filters" }));
  fireEvent.change(screen.getByRole("combobox", { name: "Links" }), {
    target: { value: "you" },
  });

  expect(
    await screen.findByText("What AI found is hidden by these filters."),
  ).toBeDefined();
  expect(dot()).toBeNull();
});

test("when the finds do not load it says so", async () => {
  const { answers } = open();
  answers[FINDS] = { status: 500 };
  fireEvent.click(await theSwitch());

  expect(await screen.findByText("What AI found did not load.")).toBeDefined();
});

test("finds come after the notes, never past 500 dots", () => {
  const graph: Graph = {
    notes: Array.from({ length: 499 }, (_, at) => ({
      id: `n${String(at)}`,
      name: "",
      type: null,
      steps: 1,
    })),
    links: [],
  };
  const item = (id: string) => ({
    entity_id: id,
    kind: "idea" as const,
    name: id,
    joins: [join],
  });

  const shown = withFinds(graph, { items: [item("a"), item("b")], total: 2 });

  expect(shown.notes).toHaveLength(500);
  expect(shown.links).toHaveLength(1);
});
