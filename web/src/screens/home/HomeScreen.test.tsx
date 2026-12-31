import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { HomeScreen } from "./HomeScreen";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  window.history.replaceState(null, "", "/");
});

const IDEA = "11111111-1111-4111-8111-111111111111";
const DRAFT = "22222222-2222-4222-8222-222222222222";
const LATER = "33333333-3333-4333-8333-333333333333";

const NOTHING = {
  today: { day: "2026-12-29", written: false, first_line: "" },
  recent: [],
  unfinished: { ideas: [], more: false },
};

function idea(id: string, name: string) {
  return {
    note_id: id,
    name,
    kind: "inbox",
    space_name: null,
    since: new Date(Date.now() - 7.5 * 24 * 60 * 60 * 1000).toISOString(),
  };
}

const FULL = {
  today: { day: "2026-12-29", written: true, first_line: "The long way." },
  recent: [
    {
      note_id: DRAFT,
      name: "Chapter four",
      type_name: null,
      space_name: "The Glass River",
      journal_day: null,
      edited_at: "2026-12-27T10:00:00Z",
    },
    {
      note_id: LATER,
      name: "Walked",
      type_name: null,
      space_name: null,
      journal_day: "2026-12-24",
      edited_at: "2026-12-28T10:00:00Z",
    },
  ],
  unfinished: { ideas: [idea(IDEA, "Water under a road")], more: true },
};

function show(email = "sam@example.com") {
  render(
    <HomeScreen email={email} timeZone="UTC" ready onSignedOut={vi.fn()} />,
  );
}

function answer(body: unknown) {
  return fakeApi({ "/home": { status: 200, body } });
}

test("a new writer sees no empty sections", async () => {
  answer(NOTHING);
  show();

  await screen.findByText("This fills as you write");
  expect(screen.queryByText("Recent work")).toBeNull();
  expect(screen.queryByText("Unfinished ideas")).toBeNull();
  const today = screen.getByRole("link", { name: "Start today’s page" });
  fireEvent.click(today);
  expect(window.location.pathname).toBe("/today");
});

test("each row says where it is from and opens its note", async () => {
  answer(FULL);
  show();

  await screen.findByRole("link", { name: "Open today’s page" });
  expect(screen.getByText("The long way.")).toBeDefined();
  expect(screen.getByText("The Glass River · 27 December")).toBeDefined();
  expect(screen.getByText("Journal · yesterday")).toBeDefined();
  expect(screen.getByText("In your Inbox for 7 days")).toBeDefined();

  fireEvent.click(screen.getByRole("link", { name: "Chapter four" }));
  expect(window.location.pathname).toBe(`/notes/${DRAFT}`);
  fireEvent.click(screen.getByRole("link", { name: "Thursday, 24 December" }));
  expect(window.location.pathname).toBe("/today/2026-12-24");
});

test("Show more reads the rest, and Show fewer puts them away", async () => {
  fakeApi({
    "/home": { status: 200, body: FULL },
    "/home/unfinished": {
      status: 200,
      body: { ideas: [idea(LATER, "The second letter")], more: false },
    },
  });
  show();

  fireEvent.click(await screen.findByRole("button", { name: "Show more" }));
  await screen.findByRole("link", { name: "The second letter" });
  fireEvent.click(screen.getByRole("button", { name: "Show fewer" }));

  expect(screen.queryByRole("link", { name: "The second letter" })).toBeNull();
});

test("if the rest cannot be read it says so", async () => {
  answer(FULL);
  show();

  fireEvent.click(await screen.findByRole("button", { name: "Show more" }));

  expect((await screen.findByRole("alert")).textContent).toContain(
    "did not load",
  );
});

test("when it does not load it can be tried again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = { "/home": "down" };
  fakeApi(answers);
  show();
  await screen.findByText("Home did not load");

  answers["/home"] = { status: 200, body: NOTHING };
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByText("This fills as you write")).toBeDefined();
});

test("offline, it shows what was last read and says so", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {
    "/home": { status: 200, body: FULL },
  };
  fakeApi(answers);
  show();
  await screen.findByRole("link", { name: "Chapter four" });
  cleanup();

  answers["/home"] = "down";
  vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);
  show();

  expect(
    await screen.findByRole("link", { name: "Chapter four" }),
  ).toBeDefined();
  expect(screen.getByRole("status").textContent).toContain("offline");
  cleanup();

  // Never to another account.
  show("other@example.com");
  expect(await screen.findByText("Home did not load")).toBeDefined();
});

test("connections show both quotes, and none found hides them", async () => {
  const note = (id: string, name: string) => ({
    note_id: id,
    name,
    passage_id: LATER,
    quote: `Words from ${name}`,
  });
  const found = {
    connection_id: IDEA,
    state: "suggested",
    reason: "Both are about rivers.",
    level: "local_only",
    found_at: "2026-12-28T10:00:00Z",
    notes: [note(IDEA, "Cities"), note(DRAFT, "Walks")],
  };
  const answers: Parameters<typeof fakeApi>[0] = {
    "/home": { status: 200, body: FULL },
    "/ai/local": { status: 200, body: { state: "running" } },
    "/home/connections": { status: 200, body: { connections: [found] } },
  };
  fakeApi(answers);
  show();
  await screen.findByText("Both are about rivers.");
  expect(screen.getByRole("link", { name: "Walks" })).toBeDefined();
  fireEvent.click(
    screen.getByRole("link", { name: "All connections on “Me”" }),
  );
  expect(window.location.hash).toBe("#library/me");
  cleanup();

  answers["/home/connections"] = { status: 200, body: { connections: [] } };
  show();
  await screen.findByRole("link", { name: "Chapter four" });
  expect(screen.queryByText("Connections")).toBeNull();
});
