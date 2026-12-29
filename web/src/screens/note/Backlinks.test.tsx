import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { Backlinks } from "./Backlinks";

const NOTE = "/notes/n1";
const LINKS = "/notes/n1/backlinks";

afterEach(() => {
  cleanup();
  window.history.pushState(null, "", "/");
});

function ok(body: unknown) {
  return { status: 200, body };
}

function note(name: string) {
  return ok({ paragraphs: [{ id: "p0", text: name }] });
}

const LONG_AGO = new Date(Date.now() - 22 * 24 * 3600 * 1000).toISOString();

function link(
  from: string,
  name: string,
  text: string | null,
  journal = false,
) {
  const passage = text === null ? null : `p-${from}`;
  return {
    link: { from_note_id: from, passage_id: passage },
    source_name: name,
    passage_text: text,
    source_is_journal: journal,
    source_edited_at: LONG_AGO,
  };
}

function show() {
  render(<Backlinks noteId="n1" stored />);
}

test("a note not stored yet has nothing linked to it", () => {
  const sent = fakeApi({});
  render(<Backlinks noteId="n1" stored={false} />);

  expect(screen.getByText(/Nothing links here yet/)).toBeDefined();
  expect(sent).toEqual([]);
});

test("it says it is loading", () => {
  fakeApi({ [NOTE]: "never", [LINKS]: "never" });
  show();

  expect(screen.getByText("Loading links…")).toBeDefined();
});

test("when nothing answers it says so, and can try again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {};
  fakeApi(answers);
  show();
  await screen.findByRole("alert");

  answers[NOTE] = note("Rivers");
  answers[LINKS] = ok([]);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByText(/Nothing links here yet/)).toBeDefined();
});

test("each note is listed once, with the sentence around the link", async () => {
  fakeApi({
    [NOTE]: note("Old survey map"),
    [LINKS]: ok([
      link("a", "Walk", null),
      link("a", "Walk", "Rain. The Old survey map helps. Then home."),
      link("b", "", null),
    ]),
  });
  show();

  const walk = await screen.findByRole("link", { name: "Walk" });
  expect(screen.getAllByRole("listitem")).toHaveLength(2);
  expect(walk.parentElement?.textContent).toBe(
    "Walk“The Old survey map helps.” 3 weeks ago",
  );
  expect(screen.getByRole("link", { name: "Untitled note" })).toBeDefined();
  expect(screen.getByText(/the link is not in its text/)).toBeDefined();
});

test("choosing a note opens it at the paragraph", async () => {
  fakeApi({
    [NOTE]: note("Rivers"),
    [LINKS]: ok([link("a", "Walk", "See Rivers")]),
  });
  show();

  fireEvent.click(await screen.findByRole("link", { name: "Walk" }));

  expect(window.location.pathname + window.location.hash).toBe(
    "/notes/a#paragraph-p-a",
  );
});

test("a journal page says Journal; another note says how long ago", async () => {
  fakeApi({
    [NOTE]: note("Rivers"),
    [LINKS]: ok([
      link("a", "Sunday, 27 December", "I kept thinking about Rivers.", true),
      link("b", "A walk", null),
    ]),
  });
  show();

  const [journal, walk] = await screen.findAllByRole("listitem");

  expect(journal?.textContent).toContain("Rivers.” Journal");
  expect(journal?.textContent).not.toContain("ago");
  expect(walk?.textContent).toContain("3 weeks ago");
  expect(walk?.textContent).not.toContain("Journal");
});

test("a link only AI made is marked, and can be removed", async () => {
  const fromAi = link("n2", "Rivers", "Ada walked there.");
  const sent = fakeApi({
    [NOTE]: note("Ada"),
    [LINKS]: ok([
      { ...fromAi, link: { ...fromAi.link, id: "l1", origin: "ai" } },
    ]),
    "DELETE /links/l1": { status: 204 },
  });
  show();
  await screen.findByRole("link", { name: "Rivers" });
  expect(screen.getByText("AI")).toBeDefined();

  fireEvent.click(
    screen.getByRole("button", { name: "Remove link from Rivers" }),
  );

  await screen.findByText("Link removed.");
  expect(screen.getByRole("button", { name: "Undo" })).toBeDefined();
  expect(sent.some((one) => one.method === "DELETE")).toBe(true);
});
