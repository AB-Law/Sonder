import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { TopicViews } from "./TopicViews";

const URL = "/notes/n1/views";

function view(id: string, day: string, more: object = {}) {
  return {
    view_id: id,
    note_id: "n2",
    passage_id: "p1",
    note_name: "Team planning",
    day,
    journal: false,
    quote: `Words ${id}`,
    ...more,
  };
}

const THREE = [
  view("a", "2026-01-14", { journal: true }),
  view("b", "2026-06-03"),
  view("c", "2026-12-09", { note_id: "n1" }),
];

afterEach(cleanup);

function ok(body: unknown) {
  return { status: 200, body };
}

function show() {
  return render(<TopicViews noteId="n1" />);
}

function press(name: string | RegExp) {
  fireEvent.click(screen.getByRole("button", { name }));
}

function rows() {
  return screen.getAllByRole("listitem").map((row) => row.textContent);
}

test("each view has its date, its words and where they are from", async () => {
  fakeApi({ [URL]: ok(THREE) });
  show();

  const link = await screen.findByRole("link", { name: "“Words a”" });
  expect(link.getAttribute("href")).toBe("/notes/n2#paragraph-p1");
  expect(screen.getByText("14 January 2026")).toBeDefined();
  expect(screen.getByText("Journal")).toBeDefined();
  expect(screen.getByText("Team planning")).toBeDefined();
  expect(screen.getByText("This note")).toBeDefined();
  expect(screen.getByRole("button", { name: "“Words c”" })).toBeDefined();
});

test("a topic with no views shows nothing", async () => {
  const sent = fakeApi({ [URL]: ok([]) });
  const { container } = show();

  await waitFor(() => {
    expect(sent).toHaveLength(1);
  });
  expect(container.textContent).toBe("");
});

test("a list that did not load can be asked for again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = { [URL]: { status: 500 } };
  fakeApi(answers);
  show();

  await screen.findByRole("alert");
  answers[URL] = ok(THREE);
  press("Try again");

  expect(await screen.findByText("14 January 2026")).toBeDefined();
});

test("answers stay where their views were, in any order, and undo", async () => {
  const sent = fakeApi({
    [URL]: ok(THREE),
    "/views/a/rejection": { status: 204 },
    "/views/b/rejection": { status: 204 },
  });
  show();
  await screen.findByText("14 January 2026");

  press("Not my view: the one from 3 June 2026");
  await screen.findByText("Removed. It will not come back.");
  press("Not my view: the one from 14 January 2026");
  await waitFor(() => {
    expect(screen.getAllByRole("button", { name: "Undo" })).toHaveLength(2);
  });
  expect(rows()[0]).toMatch(/^Removed/);
  expect(rows()[1]).toMatch(/^Removed/);
  expect(rows()[2]).toContain("Words c");

  const [first] = screen.getAllByRole("button", { name: "Undo" });
  if (!first) {
    throw new Error("no Undo");
  }
  first.focus();
  fireEvent.click(first);

  const back = await screen.findByRole("button", {
    name: "Not my view: the one from 14 January 2026",
  });
  await waitFor(() => {
    expect(document.activeElement).toBe(back);
  });
  expect(sent.map((one) => `${one.method} ${one.path}`)).toContain(
    "DELETE /views/a/rejection",
  );
});

test("an answer that was not saved says so", async () => {
  fakeApi({ [URL]: ok(THREE) });
  show();
  await screen.findByText("14 January 2026");

  press("Not my view: the one from 3 June 2026");

  expect(
    await screen.findByText("That was not saved. Try again."),
  ).toBeDefined();
});
