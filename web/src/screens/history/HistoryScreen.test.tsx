import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { HistoryScreen } from "./HistoryScreen";

const NOTE = "11111111-1111-4111-8111-111111111111";
const OLD = "22222222-2222-4222-8222-222222222222";
const NOW = "33333333-3333-4333-8333-333333333333";
const LIST = `/notes/${NOTE}/versions`;

afterEach(cleanup);

function summary(id: string, number: number, basedOn: string | null) {
  const created_at = `2026-01-0${String(number)}T10:00:00Z`;
  return { id, number, based_on_id: basedOn, created_at };
}

function version(id: string, words: string) {
  const content = { type: "doc", content: [{ words }] };
  return { status: 200, body: { id, note_id: NOTE, content } };
}

const TWO = {
  status: 200,
  body: [summary(NOW, 2, OLD), summary(OLD, 1, null)],
};

function Text({ content }: { content: object }) {
  return <p>{JSON.stringify(content)}</p>;
}

function show(unsent = false) {
  const restored = vi.fn();
  render(
    <HistoryScreen
      noteId={NOTE}
      Text={Text}
      hasUnsent={() => unsent}
      onRestoredContent={restored}
    />,
  );
  return restored;
}

test("it says it is loading", () => {
  fakeApi({ [LIST]: "never" });
  show();

  expect(screen.getByRole("status").textContent).toBe("Loading versions…");
});

test("a note saved once has one version and nothing to restore", async () => {
  fakeApi({
    [LIST]: { status: 200, body: [summary(NOW, 1, null)] },
    [`${LIST}/${NOW}`]: version(NOW, "only"),
  });
  show();

  expect(await screen.findByText(/only version so far/)).toBeTruthy();
  expect(screen.queryByRole("button", { name: /Restore/ })).toBeNull();
});

test("a note that is not there says so", async () => {
  fakeApi({ [LIST]: { status: 404 } });
  show();

  expect(await screen.findByText("There is no such note")).toBeTruthy();
});

test("no answer can be tried again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = { [LIST]: "down" };
  fakeApi(answers);
  show();

  await screen.findByText("History did not open");
  answers[LIST] = { status: 404 };
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByText("There is no such note")).toBeTruthy();
});

test("restoring sends the version on screen and says nothing was lost", async () => {
  const sent = fakeApi({
    [LIST]: TWO,
    [`${LIST}/${NOW}`]: version(NOW, "new"),
    [`${LIST}/${OLD}`]: version(OLD, "old"),
    [`${LIST}/${OLD}/restore`]: {
      status: 200,
      body: { version: { content: { type: "doc" } }, unseen: null },
    },
  });
  const restored = show();
  const button = await screen.findByRole("button", {
    name: "Restore this version",
  });
  await vi.waitFor(() => {
    expect(button.hasAttribute("disabled")).toBe(false);
  });

  fireEvent.click(button);

  expect(await screen.findByText(/Nothing was lost/)).toBeTruthy();
  const post = sent.find(({ method }) => method === "POST");
  expect(JSON.parse(post?.body ?? "{}")).toMatchObject({ based_on_id: NOW });
  expect(restored).toHaveBeenCalledWith(NOTE, { type: "doc" });
});

test("a restore with no answer is sent again with the same ID", async () => {
  const sent = fakeApi({
    [LIST]: TWO,
    [`${LIST}/${NOW}`]: version(NOW, "new"),
    [`${LIST}/${OLD}`]: version(OLD, "old"),
  });
  show();
  const button = await screen.findByRole("button", {
    name: "Restore this version",
  });
  await vi.waitFor(() => {
    expect(button.hasAttribute("disabled")).toBe(false);
  });

  fireEvent.click(button);
  await screen.findByText("That was not restored. Try again.");
  fireEvent.click(button);
  await screen.findByText("That was not restored. Try again.");

  const [first, again] = sent.filter(({ method }) => method === "POST");
  expect(again?.body).toBe(first?.body);
});

test("nothing is restored while writing has not been sent", async () => {
  const sent = fakeApi({
    [LIST]: TWO,
    [`${LIST}/${NOW}`]: version(NOW, "new"),
    [`${LIST}/${OLD}`]: version(OLD, "old"),
  });
  show(true);
  const button = await screen.findByRole("button", {
    name: "Restore this version",
  });
  await vi.waitFor(() => {
    expect(button.hasAttribute("disabled")).toBe(false);
  });

  fireEvent.click(button);

  expect(await screen.findByText(/has not reached Sonder/)).toBeTruthy();
  expect(sent.filter(({ method }) => method === "POST")).toEqual([]);
});
