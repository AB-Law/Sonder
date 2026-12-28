import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { ConflictScreen } from "./ConflictScreen";

const NOTE = "11111111-1111-4111-8111-111111111111";
const OTHER = "22222222-2222-4222-8222-222222222222";
const LATEST = "33333333-3333-4333-8333-333333333333";
const PATH = `/notes/${NOTE}/conflict`;

afterEach(cleanup);

function version(id: string, words: string) {
  const content = { type: "doc", content: [{ words }] };
  const created_at = "2026-01-02T10:00:00Z";
  return { id, note_id: NOTE, content, created_at };
}

const PAIR = {
  status: 200,
  body: {
    latest: version(LATEST, "phone"),
    other: version(OTHER, "laptop"),
  },
};

function Text({ content }: { content: object }) {
  return <p>{JSON.stringify(content)}</p>;
}

function show(unsent = false) {
  const kept = vi.fn();
  render(
    <ConflictScreen
      noteId={NOTE}
      Text={Text}
      hasUnsent={() => Promise.resolve(unsent)}
      onKept={kept}
    />,
  );
  return kept;
}

async function keepTheOther() {
  const buttons = await screen.findAllByRole("button", {
    name: "Keep this one",
  });
  const other = buttons[1];
  if (!other) {
    throw new Error("There is one button for each version.");
  }
  fireEvent.click(other);
}

test("it says it is loading", async () => {
  fakeApi({ [PATH]: "never" });
  show();

  expect((await screen.findByRole("status")).textContent).toBe(
    "Loading both versions…",
  );
});

test("a note with nothing to choose says so", async () => {
  fakeApi({ [PATH]: { status: 200, body: null } });
  show();

  expect(await screen.findByText("Nothing to choose")).toBeTruthy();
});

test("no answer can be tried again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = { [PATH]: "down" };
  fakeApi(answers);
  show();

  await screen.findByText("The versions did not open");
  answers[PATH] = { status: 404 };
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByText("There is no such note")).toBeTruthy();
});

test("both are shown, and the one chosen is sent", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {
    [`GET ${PATH}`]: PAIR,
    [`POST ${PATH}`]: { status: 200, body: version(LATEST, "laptop") },
  };
  const sent = fakeApi(answers);
  const kept = show();
  await screen.findByText(/laptop/);
  answers[`GET ${PATH}`] = { status: 200, body: null };

  await keepTheOther();

  expect(await screen.findByText("Kept the other version")).toBeTruthy();
  const post = sent.find(({ method }) => method === "POST");
  expect(JSON.parse(post?.body ?? "{}")).toMatchObject({
    latest_id: LATEST,
    other_id: OTHER,
    keep_id: OTHER,
  });
  expect(kept).toHaveBeenCalled();
});

test("a choice with no answer is sent again with the same ID", async () => {
  const sent = fakeApi({ [`GET ${PATH}`]: PAIR });
  show();

  await keepTheOther();
  await screen.findByText(/That was not saved/);
  await keepTheOther();
  await screen.findByText(/That was not saved/);

  const [first, again] = sent.filter(({ method }) => method === "POST");
  expect(again?.body).toBe(first?.body);
});

test("nothing is chosen while writing has not been sent", async () => {
  const sent = fakeApi({ [`GET ${PATH}`]: PAIR });
  show(true);

  await keepTheOther();

  expect(await screen.findByText(/has not reached Sonder/)).toBeTruthy();
  expect(sent.filter(({ method }) => method === "POST")).toEqual([]);
});
