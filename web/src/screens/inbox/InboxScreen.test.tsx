import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { announceCaptured } from "../../shared/inboxAddress";
import { fakeApi } from "../../test/fakeApi";
import { capturedWhen } from "./capturedWhen";
import { labelNames } from "./inboxApi";
import { InboxScreen } from "./InboxScreen";

const RIVER = {
  note_id: "11111111-1111-4111-8111-111111111111",
  words: "A river with a name",
  captured_at: "2026-01-02T10:00:00Z",
};
const SURVEY = {
  note_id: "22222222-2222-4222-8222-222222222222",
  words: "Ask about the survey",
  captured_at: "2026-01-01T10:00:00Z",
};
const STORY = {
  id: "33333333-3333-4333-8333-333333333333",
  name: "The Salt Road",
  kept_separate: true,
};
const SORT_RIVER = `/inbox/${RIVER.note_id}/sort`;

afterEach(cleanup);

function answers(thoughts = [RIVER, SURVEY]) {
  return {
    "GET /inbox": { status: 200, body: thoughts },
    "GET /note-types": { status: 200, body: [] },
    "GET /collections": { status: 200, body: [] },
    "GET /spaces": { status: 200, body: [STORY] },
    [SORT_RIVER]: { status: 204 },
  };
}

function sortButtons() {
  return screen.getAllByRole("button", { name: "Sort" });
}

test("says the Inbox is loading", () => {
  fakeApi({ "GET /inbox": "never" });
  render(<InboxScreen />);
  expect(screen.getByText("Loading the Inbox…")).toBeDefined();
});

test("says so when nothing is waiting", async () => {
  fakeApi(answers([]));
  render(<InboxScreen />);
  expect(await screen.findByText("Inbox clear")).toBeDefined();
});

test("offers to try again when the Inbox does not open", async () => {
  fakeApi({});
  render(<InboxScreen />);
  const again = await screen.findByRole("button", { name: "Try again" });

  fakeApi(answers());
  fireEvent.click(again);

  expect(await screen.findByText(RIVER.words)).toBeDefined();
});

test("sorts a thought by keyboard and moves on to the next", async () => {
  const sent = fakeApi(answers());
  render(<InboxScreen />);
  await screen.findByText(RIVER.words);
  const [first] = sortButtons();
  first?.focus();

  fireEvent.keyDown(document.activeElement ?? document.body, { key: "e" });
  const title = screen.getByLabelText("Title (optional)");
  fireEvent.change(title, { target: { value: "Rivers" } });
  fireEvent.click(screen.getByRole("button", { name: "Move to Library" }));

  await vi.waitFor(() => {
    expect(screen.queryByText(RIVER.words)).toBeNull();
  });
  expect(screen.getByText("Moved to the Library")).toBeDefined();
  await vi.waitFor(() => {
    expect(document.activeElement).toBe(sortButtons()[0]);
  });
  const sorting = sent.find(({ path }) => path === SORT_RIVER);
  expect(sorting?.body).toContain('"words":"Rivers"');
});

test("sorts a thought into a space and says what keeping separate means", async () => {
  const sent = fakeApi(answers());
  render(<InboxScreen />);
  await screen.findByText(RIVER.words);
  sortButtons()[0]?.click();
  await screen.findByRole("option", { name: "The Salt Road (kept separate)" });

  fireEvent.change(screen.getByLabelText("Space"), {
    target: { value: STORY.id },
  });
  expect(
    screen.getByText("It will belong only to The Salt Road."),
  ).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: "Move to Library" }));

  await vi.waitFor(() => {
    expect(screen.queryByText(RIVER.words)).toBeNull();
  });
  const sorting = sent.find(({ path }) => path === SORT_RIVER);
  expect(sorting?.body).toContain(`"space_id":"${STORY.id}"`);
});

test("accepting the suggestion only fills in the space choice", async () => {
  const sent = fakeApi({
    ...answers(),
    [`GET /notes/${RIVER.note_id}/space-suggestion`]: {
      status: 200,
      body: { space: STORY },
    },
  });
  render(<InboxScreen />);
  await screen.findByText(RIVER.words);
  sortButtons()[0]?.click();

  fireEvent.click(
    await screen.findByRole("button", { name: "Accept The Salt Road" }),
  );

  const list = screen.getByLabelText<HTMLSelectElement>("Space");
  expect(list.value).toBe(STORY.id);
  expect(document.activeElement).toBe(list);
  expect(sent.filter(({ method }) => method !== "GET")).toEqual([]);
});

test("keeps the thought and says so when it cannot be moved", async () => {
  fakeApi({ ...answers(), [SORT_RIVER]: "down" });
  render(<InboxScreen />);
  await screen.findByText(RIVER.words);
  const [first] = sortButtons();
  first?.click();

  fireEvent.click(
    await screen.findByRole("button", { name: "Move to Library" }),
  );

  const problem = await screen.findByRole("alert");
  expect(problem.textContent).toContain("could not move");
  expect(screen.getAllByText(RIVER.words).length).toBeGreaterThan(0);
});

test("shows a thought captured while it is open", async () => {
  fakeApi(answers([]));
  render(<InboxScreen />);
  await screen.findByText("Inbox clear");

  fakeApi(answers([SURVEY]));
  announceCaptured();

  expect(await screen.findByText(SURVEY.words)).toBeDefined();
});

test("reads each label once, however it is typed", () => {
  expect(labelNames("#water #Water, old cities")).toEqual([
    "Water",
    "old cities",
  ]);
});

test("says when a thought was captured", () => {
  const now = new Date(2026, 0, 10, 12);
  const on = (day: number) => new Date(2026, 0, day, 8, 40).toISOString();

  expect(capturedWhen(on(10), now)).toMatch(/^Today, 8:40/);
  expect(capturedWhen(on(9), now)).toBe("Yesterday");
  expect(capturedWhen(on(6), now)).toBe("Tuesday");
  expect(capturedWhen(on(1), now)).toBe("1 January 2026");
});

test("opens a thought, or deletes it after asking", async () => {
  const sent = fakeApi({
    ...answers(),
    [`DELETE /notes/${RIVER.note_id}`]: { status: 204 },
  });
  render(<InboxScreen />);
  await screen.findByText(RIVER.words);
  const [open] = screen.getAllByRole("link", { name: "Open" });
  expect(open?.getAttribute("href")).toBe(`/notes/${RIVER.note_id}`);
  const [remove] = screen.getAllByRole("button", { name: "Delete" });

  if (remove) {
    fireEvent.click(remove);
  }
  expect(screen.getByText("Delete this thought for good?")).toBeDefined();
  expect(sent.filter((each) => each.method === "DELETE")).toHaveLength(0);
  fireEvent.click(screen.getByRole("button", { name: "Delete for good" }));

  expect(await screen.findByText("Deleted")).toBeDefined();
  expect(screen.queryByText(RIVER.words)).toBeNull();
  expect(screen.getByText(SURVEY.words)).toBeDefined();
});
