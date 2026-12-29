import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, beforeAll, expect, test, vi } from "vitest";

import { fakeApi, type Sent } from "../../../test/fakeApi";
import { SpaceScreen } from "./SpaceScreen";

const ID = "11111111-1111-4111-8111-111111111111";
const TYPE = "22222222-2222-4222-8222-222222222222";
const NOTE = "33333333-3333-4333-8333-333333333333";
const SPACE = {
  id: ID,
  name: "City research",
  template: "research",
  switches: { status: false, timeline: false },
  blocks: [{ note_type_id: TYPE }],
  kept_separate: false,
};
const BLOCK = { note_type_id: TYPE, type_name: "Source", notes: [] };

beforeAll(() => {
  // The test page has no dialogs of its own.
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true;
  };
  HTMLDialogElement.prototype.close = function () {
    this.open = false;
    this.dispatchEvent(new Event("close"));
  };
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  window.history.replaceState(null, "", "/");
});

const ok = (body?: object) => ({ status: body ? 200 : 204, body });
const ANSWERS = {
  [`GET /spaces/${ID}`]: ok(SPACE),
  [`/spaces/${ID}/overview`]: ok([BLOCK]),
  "/note-types": ok([{ id: TYPE, name: "Source", fields: [] }]),
};

function press(role: string, name: string) {
  fireEvent.click(screen.getByRole(role, { name }));
}

async function openSettings(answers: Parameters<typeof fakeApi>[0] = {}) {
  const sent = fakeApi({ ...ANSWERS, ...answers });
  render(<SpaceScreen id={ID} />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Space settings" }),
  );
  return sent;
}

function changes(sent: Sent[]) {
  return sent.filter((each) => each.method !== "GET");
}

test("renames and switches, storing each change", async () => {
  const sent = await openSettings({
    [`/spaces/${ID}/name`]: ok(SPACE),
    [`/spaces/${ID}/switches`]: ok(SPACE),
  });
  fireEvent.change(screen.getByLabelText("Name"), {
    target: { value: " Rivers " },
  });
  press("switch", "Timeline");
  press("button", "Done");

  await waitFor(() => {
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  expect(changes(sent).map(({ path, body }) => [path, body])).toEqual([
    [`/spaces/${ID}/switches`, '{"status":false,"timeline":true}'],
    [`/spaces/${ID}/name`, '{"name":"Rivers"}'],
  ]);
});

test("says when a change is not saved, and stays open", async () => {
  await openSettings({ [`/spaces/${ID}/name`]: "down" });
  fireEvent.change(screen.getByLabelText("Name"), {
    target: { value: "Rivers" },
  });
  press("button", "Done");
  expect((await screen.findByRole("alert")).textContent).toContain("not saved");
  expect(screen.getByRole("dialog")).toBeTruthy();
});

test("asks before keeping separate, then splits what is shared", async () => {
  const jane = { id: NOTE, name: "Jane Jacobs", reasons: ["journal"] };
  const walk = { id: TYPE, name: "A walk", reasons: ["other_space"] };
  const refused = (...shared: object[]) => ({
    status: 409,
    body: { detail: "Split these notes first.", shared },
  });
  const path = `/spaces/${ID}/separate`;
  const answers: Parameters<typeof fakeApi>[0] = { [path]: refused(jane) };
  const sent = fakeApi(Object.assign(answers, ANSWERS));
  render(<SpaceScreen id={ID} />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Space settings" }),
  );
  press("switch", "Keep separate");
  expect(changes(sent)).toEqual([]);
  press("button", "Keep separate");
  expect(await screen.findByText("A journal page")).toBeTruthy();

  // A second note turns out to be shared: it is added, and nothing has changed.
  answers[path] = refused(walk);
  press("button", "Split and keep separate");
  expect(await screen.findByText("Also in another space")).toBeTruthy();
  expect(
    screen.getByRole("heading", { name: "Split 2 notes first" }),
  ).toBeTruthy();

  answers[path] = ok(SPACE);
  press("button", "Split and keep separate");
  await waitFor(() => {
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  expect(changes(sent).at(-1)?.body).toBe(
    JSON.stringify({ choices: { [NOTE]: "copy", [TYPE]: "take_out" } }),
  );
});

test("asks before removing, and says why it cannot", async () => {
  await openSettings({ [`DELETE /spaces/${ID}`]: { status: 409 } });
  press("button", "Remove space");
  press("button", "Remove space");
  expect((await screen.findByRole("alert")).textContent).toContain(
    "Take the notes out",
  );
});

test("removes the space and goes back to the list", async () => {
  await openSettings({ [`DELETE /spaces/${ID}`]: ok() });
  press("button", "Remove space");
  press("button", "Remove space");
  await waitFor(() => {
    expect(window.location.hash).toBe("#spaces");
  });
});

test("a new note is made in the space, and a second try finishes it", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {
    ...ANSWERS,
    "POST /notes": { status: 201, body: {} },
  };
  const first = fakeApi(answers);
  render(<SpaceScreen id={ID} />);
  const add = await screen.findByRole("button", { name: "+ New source" });
  fireEvent.click(add);
  expect((await screen.findByRole("alert")).textContent).toContain("not saved");

  const posted = first.find((each) => each.method === "POST");
  const noteId = /"note_id":"([^"]+)"/.exec(posted?.body ?? "")?.[1] ?? "";
  const second = fakeApi({
    ...answers,
    [`/notes/${noteId}/type`]: ok({}),
    [`/spaces/${ID}/notes/${noteId}`]: ok(),
  });
  fireEvent.click(add);

  await waitFor(() => {
    expect(window.location.pathname).toBe(`/notes/${noteId}`);
  });
  expect(changes(second).map((each) => each.body)[0]).toBe(posted?.body);
});
