import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { RelatedNotes } from "./RelatedNotes";

const URL = "/notes/n1/related";
const ONE = {
  link_id: "l1",
  note_id: "n2",
  name: "The Hidden Thames",
  kind_name: "Book",
  reason: "Both describe rivers buried to make room for roads.",
  here: { passage_id: "p1", quote: "put the water under the road." },
  there: { passage_id: "p2", quote: "The Fleet was bricked over." },
  level: "local_only",
};

afterEach(cleanup);

function ok(body: unknown) {
  return { status: 200, body };
}

function related(state: string, notes: object[] = []) {
  return ok({ state, related: notes });
}

function local(state: string) {
  return ok({ state, model: "m", models: [] });
}

function show() {
  render(<RelatedNotes noteId="n1" />);
}

function press(name: string | RegExp) {
  fireEvent.click(screen.getByRole("button", { name }));
}

test.each([
  ["read", /No related notes yet/],
  ["waiting", /shortly after you stop writing/],
  ["not_read", /after you next change/],
  ["no_ai", /not compared/],
])("an empty %s note says so", async (state, words) => {
  fakeApi({ [URL]: related(state), "/ai/local": local("running") });
  show();

  await screen.findByText(words);
});

test("it says when it waits for the model on this computer", async () => {
  fakeApi({ [URL]: related("waiting"), "/ai/local": local("off") });
  show();

  await screen.findByText(/when AI on this computer is running/);
});

test("a related note shows why, both quotes and where it was compared", async () => {
  fakeApi({ [URL]: related("read", [ONE]) });
  show();

  const link = await screen.findByRole("link", { name: ONE.name });
  expect(link.getAttribute("href")).toBe("/notes/n2#paragraph-p2");
  expect(screen.getByText("Book")).toBeDefined();
  expect(screen.getByText(ONE.reason)).toBeDefined();
  expect(screen.getByText("“The Fleet was bricked over.”")).toBeDefined();
  expect(screen.getByText(/because one note is private/)).toBeDefined();
});

test("a note not yet compared lists what other notes found, and no more", async () => {
  fakeApi({ [URL]: related("not_read", [ONE]) });
  show();

  await screen.findByRole("link", { name: ONE.name });
  expect(screen.queryByText(/after you next change/)).toBeNull();
});

test("Not related removes the link, and can be undone", async () => {
  const sent = fakeApi({
    [URL]: related("read", [ONE]),
    [`POST ${URL}`]: { status: 204 },
    "DELETE /links/l1": { status: 204 },
  });
  show();
  await screen.findByRole("link", { name: ONE.name });

  press(`Not related: ${ONE.name}`);
  await screen.findByText("Removed.");
  press("Undo");

  await screen.findByRole("button", { name: `Not related: ${ONE.name}` });
  const back = sent.find((one) => one.method === "POST");
  expect(JSON.parse(back?.body ?? "{}")).toEqual({
    to_note_id: "n2",
    reason: ONE.reason,
    here: ONE.here,
    there: ONE.there,
  });
});

test("when it did not load, or AI failed, you can try again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {};
  const sent = fakeApi(answers);
  show();
  await screen.findByText("Related notes did not load.");

  answers[URL] = related("failed");
  press("Try again");
  await screen.findByText(/could not look for related notes/);

  answers["POST /ai/jobs/retry"] = { status: 204 };
  answers[URL] = related("read");
  press("Try again");

  await waitFor(() => {
    expect(screen.getByText("No related notes yet.")).toBeDefined();
  });
  expect(sent.some((one) => one.body.includes("relate_notes"))).toBe(true);
});
