import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../../test/fakeApi";
import { MeTab } from "./MeTab";

afterEach(cleanup);

function ok(body: unknown) {
  return { status: 200, body };
}

function connection(id: string, extra: object = {}) {
  return {
    connection_id: id,
    state: "suggested",
    reason: `Reason ${id}`,
    level: "cloud_allowed",
    found_at: "2026-01-05T10:00:00Z",
    notes: [
      { note_id: "n1", name: "Rivers", passage_id: "p1", quote: "water" },
      { note_id: "n2", name: "A day", passage_id: "p2", quote: "rain" },
    ],
    ...extra,
  };
}

const SOURCES = [
  {
    note_id: "n1",
    kind: "note",
    type_name: "Idea",
    edited_at: "2025-12-03T10:00:00Z",
  },
  {
    note_id: "n2",
    kind: "journal",
    type_name: null,
    edited_at: "2025-12-03T10:00:00Z",
  },
];

function me(extra: object = {}) {
  return ok({
    waiting: false,
    failed: false,
    connections: [],
    sources: SOURCES,
    ...extra,
  });
}

function api(
  connections: Parameters<typeof fakeApi>[0][string],
  local = "running",
  keys: unknown[] = [],
) {
  const answers: Parameters<typeof fakeApi>[0] = {
    "/connections": connections,
    "/ai/local": ok({ model: "m", models: ["m"], state: local }),
    "/ai/settings": ok({ company: "anthropic", model: "", keys, models: [] }),
    "PUT /connections/a": { status: 204 },
  };
  return { answers, sent: fakeApi(answers) };
}

const press = (name: string | RegExp) => {
  fireEvent.click(screen.getByRole("button", { name }));
};

test("shows each quote, where it is from, and what is private", async () => {
  api(me({ connections: [connection("a", { level: "local_only" })] }));
  render(<MeTab />);

  await screen.findByRole("heading", { name: "Reason a" });
  expect(screen.getByText("Idea · 3 December 2025")).toBeTruthy();
  expect(screen.getByText("Journal · Private")).toBeTruthy();
  expect(screen.getByText(/Compared on this computer only/)).toBeTruthy();
  expect(
    screen.getByRole("link", { name: "Rivers" }).getAttribute("href"),
  ).toBe("/notes/n1#paragraph-p1");
});

test("with nothing found it says so", async () => {
  api(me());
  render(<MeTab />);

  await screen.findByRole("heading", { name: "Nothing found yet" });
});

test("says when AI is still looking", async () => {
  api(me({ waiting: true }));
  render(<MeTab />);

  await screen.findByText("Looking through your notes…");
  expect(screen.queryByText("Nothing found yet")).toBeNull();
});

test("says when some notes could not be compared", async () => {
  api(me({ failed: true }));
  render(<MeTab />);

  await screen.findByText(/Some notes could not be compared/);
});

test("when nothing answers it says so, and can try again", async () => {
  const { answers } = api("down");
  render(<MeTab />);
  await screen.findByRole("heading", { name: "Me did not open" });

  answers["/connections"] = me();
  press("Try again");

  await screen.findByRole("heading", { name: "Nothing found yet" });
});

test("with the local model off, private ones are offered only if kept", async () => {
  const connections = [
    connection("a", { level: "local_only" }),
    connection("b"),
    connection("c", { level: "local_only", state: "kept" }),
  ];
  api(me({ connections }), "off", [{ company: "anthropic" }]);
  render(<MeTab />);

  await screen.findByText("private notes are not included");
  expect(screen.queryByRole("heading", { name: "Reason a" })).toBeNull();
  expect(screen.getByRole("heading", { name: "Reason b" })).toBeTruthy();
  press("Kept (1)");
  expect(screen.getByRole("heading", { name: "Reason c" })).toBeTruthy();
});

test("with no AI at all it says nothing new can be compared", async () => {
  api(me(), "off");
  render(<MeTab />);

  await screen.findByText(/No AI is running/);
});

test("the last one can be rejected and brought back", async () => {
  const { answers, sent } = api(me({ connections: [connection("a")] }));
  render(<MeTab />);
  await screen.findByRole("heading", { name: "Reason a" });

  answers["/connections"] = me();
  press("Reject");
  await screen.findByText("Rejected. It will not be suggested again.");
  const undo = screen.getByRole("button", { name: "Undo" });
  expect(document.activeElement).toBe(undo);

  answers["/connections"] = me({ connections: [connection("a")] });
  fireEvent.click(undo);

  await screen.findByRole("heading", { name: "Reason a" });
  await waitFor(() => {
    expect(
      sent.filter((one) => one.method === "PUT").map((one) => one.body),
    ).toEqual(['{"state":"rejected"}', '{"state":"suggested"}']);
  });
});
