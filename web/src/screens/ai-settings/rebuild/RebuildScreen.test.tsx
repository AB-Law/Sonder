import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { fakeApi } from "../../../test/fakeApi";
import { RebuildScreen } from "./RebuildScreen";

afterEach(cleanup);

const ok = (body?: unknown) => ({ status: 200, body });

const OPTIONS = {
  local: { model: "gemma4:12b", notes: 312, minutes: 130 },
  cloud: {
    company: "anthropic",
    model: "claude-haiku-5-5",
    cloud_notes: 214,
    private_notes: 98,
    cost_microdollars: 900_000,
    left_microdollars: 3_160_000,
    cap_microdollars: 5_000_000,
  },
};
const SPENDING = {
  spent_microdollars: 1_840_000,
  cap_microdollars: 5_000_000,
  paused: false,
  resets_on: "2027-01-01",
};
const change = (name: string) => ({
  kind: "person",
  name,
  to_name: "",
  note_id: "11111111-1111-4111-8111-111111111111",
  note_name: "Rivers",
  quote: "her grandmother",
});
const COMPARISON = {
  current: { items: 86, links: 142, questions: 3 },
  new: { items: 94, links: 151, questions: 5 },
  answers_kept: 14,
  added: ["Ada", "Ben", "Cai", "Dee", "Eli", "Fay"].map(change),
  gone: [],
};

function answers(
  state: string,
  more: Record<string, ReturnType<typeof ok>> = {},
) {
  return {
    "GET /ai/rebuild": ok({ state, choice: "local", done: 128, total: 312 }),
    "GET /ai/rebuild/options": ok(OPTIONS),
    "GET /ai/spending": ok(SPENDING),
    "GET /ai/rebuild/comparison": ok(COMPARISON),
    ...more,
  };
}

const press = async (name: string) => {
  fireEvent.click(await screen.findByRole("button", { name }));
};
const changes = (sent: { method: string; path: string }[]) =>
  sent.filter(({ method }) => method !== "GET");

test("shows the cost of each choice before it starts", async () => {
  const sent = fakeApi(answers("none"));
  render(<RebuildScreen />);
  expect(await screen.findByText(/312 notes, about 2 hours/)).toBeDefined();

  fireEvent.change(screen.getByLabelText("Read with"), {
    target: { value: "cloud" },
  });
  expect(screen.getByText("About $0.90.")).toBeDefined();
  expect(screen.getByText(/214 notes go to Anthropic; 98/)).toBeDefined();
  expect(changes(sent)).toEqual([]);

  fakeApi(
    answers("reading", { "POST /ai/rebuild": { status: 204, body: null } }),
  );
  await press("Start reading");
  expect(await screen.findByText("128 of 312")).toBeDefined();
});

test("cancelled halfway, the old results stay", async () => {
  const sent = fakeApi(
    answers("reading", { "DELETE /ai/rebuild": { status: 204, body: null } }),
  );
  render(<RebuildScreen />);
  await press("Cancel");
  expect(changes(sent)).toEqual([]);

  const after = fakeApi(
    answers("none", { "DELETE /ai/rebuild": { status: 204, body: null } }),
  );
  await press("Stop reading");

  expect(await screen.findByText(/Stopped\. Nothing changed/)).toBeDefined();
  expect(changes(after).map(({ method, path }) => `${method} ${path}`)).toEqual(
    ["DELETE /ai/rebuild"],
  );
});

test("shows the differences, and uses them only after asking", async () => {
  const sent = fakeApi(
    answers("ready", {
      "POST /ai/rebuild/accept": { status: 204, body: null },
    }),
  );
  render(<RebuildScreen />);
  expect(
    await screen.findByText("All 14 of your answers are kept."),
  ).toBeDefined();
  expect(screen.queryByText("Person: Fay")).toBeNull();
  await press("Show all 6");
  expect(screen.getByText("Person: Fay")).toBeDefined();

  await press("Use the new results");
  expect(changes(sent)).toEqual([]);
  const yes = screen.getAllByRole("button", { name: "Use the new results" });
  fireEvent.click(yes[yes.length - 1] ?? document.body);

  expect(
    await screen.findByText("You are using the new results"),
  ).toBeDefined();
  expect(screen.getByText(/5 questions are waiting/)).toBeDefined();
});

test("today's results can be kept", async () => {
  fakeApi(answers("ready"));
  render(<RebuildScreen />);
  await press("Keep today's results");
  fakeApi(
    answers("none", { "DELETE /ai/rebuild": { status: 204, body: null } }),
  );
  await press("Throw away the new ones");
  expect(await screen.findByText(/Kept today's results\./)).toBeDefined();
});

test("a pause says why, and can go on", async () => {
  const sent = fakeApi(
    answers("paused_limit", {
      "POST /ai/rebuild/go-on": { status: 204, body: null },
    }),
  );
  render(<RebuildScreen />);
  expect(await screen.findByText(/or on 1 January/)).toBeDefined();
  await press("Go on from here");
  await vi.waitFor(() => {
    expect(changes(sent).map(({ path }) => path)).toEqual([
      "/ai/rebuild/go-on",
    ]);
  });
});
