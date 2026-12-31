import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { FoundInNote } from "./FoundInNote";

const FOUND = "/notes/n1/found";
const LINK = {
  link_id: "l1",
  to_note_id: "n2",
  name: "Old survey map",
  kind: "relates_to",
  passage_id: "p1",
  quote: "The old survey map marks streams.",
};
const PERSON = {
  entity_id: "e1",
  kind: "person",
  name: "Ada Okafor",
  level: "local_only",
  places: [{ mention_id: "m1", passage_id: "p2", quote: "Ada Okafor says." }],
};

afterEach(cleanup);

function ok(body: unknown) {
  return { status: 200, body };
}

const DONE = { status: 204 };

function found(
  state: string,
  links: object[] = [],
  items: object[] = [],
  questions: object[] = [],
) {
  return ok({ state, links, items, questions });
}

function show() {
  render(<FoundInNote noteId="n1" />);
}

function press(name: string | RegExp) {
  fireEvent.click(screen.getByRole("button", { name }));
}

test("it says it is loading", () => {
  fakeApi({ [FOUND]: "never" });
  show();

  expect(screen.getByText("Loading what AI found…")).toBeDefined();
});

test("when nothing answers it says so, and can try again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {};
  fakeApi(answers);
  show();
  await screen.findByText("What AI found did not load.");

  answers[FOUND] = found("read");
  press("Try again");

  await screen.findByText("Nothing to link in this note.");
});

test.each([
  ["waiting", /has not read the latest words/],
  ["not_read", /after you next change it/],
  ["no_ai", /No AI reads this note/],
  ["read", /Nothing to link/],
])("a %s note says where AI is with it", async (state, words) => {
  fakeApi({ [FOUND]: found(state) });
  show();

  expect(await screen.findByText(words)).toBeDefined();
});

test("a failed read can be asked for again", async () => {
  const sent = fakeApi({
    [FOUND]: found("failed"),
    "/ai/jobs/retry": DONE,
  });
  show();
  await screen.findByText(/AI could not read this note/);

  press("Try again");

  await waitFor(() => {
    expect(sent.map((one) => one.path)).toContain("/ai/jobs/retry");
  });
});

test("a removed link leaves an Undo that has the focus", async () => {
  const sent = fakeApi({
    [FOUND]: found("read", [LINK]),
    "DELETE /links/l1": DONE,
    "POST /notes/n1/found/links": DONE,
  });
  show();
  await screen.findByText(/The old survey map/);

  press("Remove link to Old survey map");
  await screen.findByText("Link removed.");
  const undo = screen.getByRole("button", { name: "Undo" });
  expect(document.activeElement).toBe(undo);
  fireEvent.click(undo);

  await waitFor(() => {
    expect(screen.queryByText("Link removed.")).toBeNull();
  });
  expect(sent.some((one) => one.path === "/notes/n1/found/links")).toBe(true);
});

test("a found person can be rejected, and brought back", async () => {
  const sent = fakeApi({
    [FOUND]: found("read", [], [PERSON]),
    "DELETE /found/mentions/m1": DONE,
    "POST /notes/n1/found/items": DONE,
  });
  show();
  await screen.findByText("Ada Okafor");

  press("Reject Ada Okafor");
  await screen.findByText("Removed.");
  press("Undo");

  await waitFor(() => {
    expect(screen.queryByText("Removed.")).toBeNull();
  });
  expect(sent.some((one) => one.path === "/notes/n1/found/items")).toBe(true);
});

test("a refusal is said, and the row stays", async () => {
  fakeApi({
    [FOUND]: found("read", [LINK]),
    "DELETE /links/l1": { status: 500 },
  });
  show();
  await screen.findByText(/The old survey map/);

  press("Remove link to Old survey map");

  await screen.findByText("That was not saved. Try again.");
  expect(screen.getByRole("button", { name: /Remove link/ })).toBeDefined();
});

test("a note made from private words is private, and linked", async () => {
  const sent = fakeApi({
    [FOUND]: found("read", [], [PERSON]),
    "POST /notes/find-by-name": ok({ notes: [] }),
    "POST /notes": ok({ id: "v1" }),
    "POST /links": ok({ id: "l2" }),
  });
  show();
  await screen.findByText("Ada Okafor");

  press("Make a note for Ada Okafor");

  // The privacy call has a new note's ID in it, so no answer is set up for it.
  await screen.findByText(/It could not be marked private/);
  const privacy = sent.find((one) => one.path.endsWith("/privacy"));
  expect(privacy?.body).toBe('{"setting":"local_only"}');
  expect(sent.some((one) => one.path === "/links")).toBe(true);
});

const QUESTION = {
  suggestion_id: "s1",
  note_id: "n1",
  passage_id: "p3",
  kind: "person",
  name: "the minister",
  quote: "The minister signed the order.",
  target_note_id: "n3",
  target_entity_id: null,
  target_name: "The minister",
};

test.each([
  ["Yes, link it to The minister", "approve", "Linked to The minister."],
  ["No, this is not The minister", "reject", "Not linked."],
])("pressing %s answers, and can be undone", async (button, path, words) => {
  const sent = fakeApi({
    [FOUND]: found("read", [], [], [QUESTION]),
    [`/found/questions/s1/${path}`]: DONE,
    "/found/questions/s1/take-back": DONE,
  });
  show();
  await screen.findByText(/Is this your note/);

  press(button);
  await screen.findByText(words);
  press("Undo");

  await screen.findByText(/Is this your note/);
  expect(sent.map((one) => one.path)).toContain(
    "/found/questions/s1/take-back",
  );
});

test.each([
  ["stays where you have moved it", "Reject Ada Okafor", "Reject Ada Okafor"],
  [
    "goes to Undo when its button goes",
    "Remove link to Old survey map",
    "Undo",
  ],
])("the focus %s", async (_, focused, after) => {
  fakeApi({
    [FOUND]: found("read", [LINK], [PERSON]),
    "/links/l1": DONE,
  });
  show();
  const remove = await screen.findByRole("button", {
    name: "Remove link to Old survey map",
  });
  remove.focus();
  fireEvent.click(remove);
  screen.getByRole("button", { name: focused }).focus();

  await screen.findByText("Link removed.");

  expect(document.activeElement).toBe(
    screen.getByRole("button", { name: after }),
  );
});
