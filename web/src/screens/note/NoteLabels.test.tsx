import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { NoteLabels } from "./NoteLabels";

const WATER = { id: "t1", name: "water" };
const OF_NOTE = { tags: "/notes/n1/tags", topics: "/notes/n1/collections" };
const INPUT = "Add a topic, or a label starting with #";

afterEach(cleanup);

function ok(body: unknown) {
  return { status: 200, body };
}

function add(words: string) {
  const input = screen.getByRole("textbox", { name: INPUT });
  fireEvent.change(input, { target: { value: words } });
  fireEvent.keyDown(input, { key: "Enter" });
  return input;
}

test("it says it is loading", () => {
  fakeApi({ [OF_NOTE.tags]: "never", [OF_NOTE.topics]: "never" });
  render(<NoteLabels noteId="n1" />);

  expect(screen.getByText("Loading topics and labels…")).toBeDefined();
});

test("when nothing answers it says so, and can try again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {};
  fakeApi(answers);
  render(<NoteLabels noteId="n1" />);
  await screen.findByRole("alert");

  answers[OF_NOTE.tags] = ok([]);
  answers[OF_NOTE.topics] = ok([]);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByRole("textbox", { name: INPUT })).toBeDefined();
});

test("#words add a label, reusing one of that name", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {
    [OF_NOTE.tags]: ok([]),
    [OF_NOTE.topics]: ok([]),
    "/tags": ok([WATER]),
    "/tags/t1/notes/n1": { status: 204 },
  };
  const sent = fakeApi(answers);
  render(<NoteLabels noteId="n1" />);
  await screen.findByRole("textbox", { name: INPUT });

  answers[OF_NOTE.tags] = ok([WATER]);
  add("#Water");

  expect(
    await screen.findByRole("button", { name: "Remove label water" }),
  ).toBeDefined();
  expect(sent.filter(({ method }) => method === "POST")).toEqual([]);
});

test("a topic that was not added keeps the words", async () => {
  fakeApi({ [OF_NOTE.tags]: ok([]), [OF_NOTE.topics]: ok([]) });
  render(<NoteLabels noteId="n1" />);
  await screen.findByRole("textbox", { name: INPUT });

  const input = add("City research");

  expect((await screen.findByRole("alert")).textContent).toContain(
    "was not added",
  );
  expect(input).toHaveProperty("value", "City research");
});

test("removing a label takes the note out of it, and keeps focus", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {
    [OF_NOTE.tags]: ok([WATER]),
    [OF_NOTE.topics]: ok([]),
    "DELETE /tags/t1/notes/n1": { status: 204 },
  };
  fakeApi(answers);
  render(<NoteLabels noteId="n1" />);
  const chip = await screen.findByRole("button", {
    name: "Remove label water",
  });

  answers[OF_NOTE.tags] = ok([]);
  fireEvent.click(chip);

  expect(document.activeElement).toBe(
    screen.getByRole("textbox", { name: INPUT }),
  );
  await expect.poll(() => screen.queryByText(/#water/)).toBeNull();
});
