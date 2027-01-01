import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, beforeAll, expect, test, vi } from "vitest";

import { keepUntilSaved } from "../../../shared/pendingSaves";
import { fakeApi } from "../../../test/fakeApi";
import { SpaceScreen } from "./SpaceScreen";

const ID = "11111111-1111-4111-8111-111111111111";
const SPACE = {
  id: ID,
  name: "The Salt Road",
  template: "story",
  switches: { status: false, timeline: false },
  blocks: [],
  kept_separate: false,
};
const PEOPLE = {
  note_type_id: "22222222-2222-4222-8222-222222222222",
  type_name: "Character",
  notes: [{ id: ID, name: "Maya", preview: "Keeps the ledger." }],
};
const PLACES = {
  note_type_id: "33333333-3333-4333-8333-333333333333",
  type_name: "Place",
  notes: [],
};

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
});

function answers(blocks: object[]) {
  const types = [PEOPLE, PLACES].map((block) => ({
    id: block.note_type_id,
    name: block.type_name,
    fields: [],
  }));
  return {
    [`GET /spaces/${ID}`]: { status: 200, body: SPACE },
    [`/spaces/${ID}/overview`]: { status: 200, body: blocks },
    "/note-types": { status: 200, body: types },
    [`/spaces/${ID}/blocks`]: { status: 200, body: SPACE },
  };
}

function button(name: string) {
  return screen.getByRole("button", { name });
}

function headings() {
  return screen
    .queryAllByRole("heading", { level: 2 })
    .map((each) => each.textContent);
}

/** What is sent to store these blocks in this order. */
function arranged(...blocks: { note_type_id: string }[]) {
  return JSON.stringify({
    blocks: blocks.map(({ note_type_id }) => ({ note_type_id })),
  });
}

test("lists each block's notes, and says when a block is empty", async () => {
  fakeApi(answers([PEOPLE, PLACES]));
  render(<SpaceScreen id={ID} />);
  expect(await screen.findByRole("link", { name: "Maya" })).toBeTruthy();
  expect(screen.getByText("No place yet.")).toBeTruthy();
  expect(headings()).toEqual(["Characters", "Places"]);
});

test("waits for text still being saved before it reads the notes", async () => {
  fakeApi(answers([PEOPLE, PLACES]));
  let saved: () => void = vi.fn();
  keepUntilSaved(
    new Promise((resolve) => {
      saved = () => {
        resolve();
      };
    }),
  );
  render(<SpaceScreen id={ID} />);
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(screen.queryByRole("link", { name: "Maya" })).toBeNull();
  saved();
  expect(await screen.findByRole("link", { name: "Maya" })).toBeTruthy();
});

test("a space with no blocks says so, and one can be added", async () => {
  const api = answers([]);
  fakeApi(api);
  render(<SpaceScreen id={ID} />);
  expect(await screen.findByText("Nothing here yet")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Arrange" })).toBeNull();

  fireEvent.click(button("+ Add block"));
  api[`/spaces/${ID}/overview`] = { status: 200, body: [PLACES] };
  fakeApi(api);
  fireEvent.click(button("Places"));

  expect(await screen.findByText("Added Places")).toBeTruthy();
  expect(headings()).toContain("Places");
});

test("removes a block and takes it back", async () => {
  const api = answers([PEOPLE, PLACES]);
  fakeApi(api);
  render(<SpaceScreen id={ID} />);
  fireEvent.click(await screen.findByRole("button", { name: "Arrange" }));

  api[`/spaces/${ID}/overview`] = { status: 200, body: [PLACES] };
  const sent = fakeApi(api);
  fireEvent.click(button("Remove Characters"));
  await waitFor(() => {
    expect(document.activeElement).toBe(button("Undo"));
  });
  api[`/spaces/${ID}/overview`] = { status: 200, body: [PEOPLE, PLACES] };
  fireEvent.click(button("Undo"));
  expect(await screen.findByText("Characters is back")).toBeTruthy();

  const bodies = sent.filter((each) => each.method === "PUT");
  expect(bodies.map((each) => each.body)).toEqual([
    arranged(PLACES),
    arranged(PEOPLE, PLACES),
  ]);
});

test("keeps the order and says so when a change is not saved", async () => {
  fakeApi({ ...answers([PEOPLE, PLACES]), [`/spaces/${ID}/blocks`]: "down" });
  render(<SpaceScreen id={ID} />);
  fireEvent.click(await screen.findByRole("button", { name: "Arrange" }));
  fireEvent.click(button("Move down Characters"));
  expect((await screen.findByRole("alert")).textContent).toContain("not saved");
  expect(headings()).toEqual(["Characters", "Places"]);
});

test("changes nothing while offline", async () => {
  vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);
  fakeApi(answers([PEOPLE]));
  render(<SpaceScreen id={ID} />);
  fireEvent.click(await screen.findByRole("button", { name: "+ Add block" }));
  fireEvent.click(button("Arrange"));
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(screen.queryByRole("button", { name: /Remove/ })).toBeNull();
});

test("tells a space that is not there from one that did not open", async () => {
  fakeApi({ ...answers([]), [`GET /spaces/${ID}`]: { status: 404 } });
  render(<SpaceScreen id={ID} />);
  expect(await screen.findByText("There is no such space")).toBeTruthy();
  cleanup();

  fakeApi({});
  render(<SpaceScreen id={ID} />);
  expect((await screen.findByRole("alert")).textContent).toContain(
    "did not open",
  );
});

test("shows and filters status only while labels are on", async () => {
  const marked = {
    ...PEOPLE,
    notes: [{ id: ID, name: "Maya", preview: "", status: "canon" }],
  };
  const space = { ...SPACE, switches: { status: true, timeline: false } };
  fakeApi({
    ...answers([marked]),
    [`GET /spaces/${ID}`]: { status: 200, body: space },
  });
  render(<SpaceScreen id={ID} />);
  expect(await screen.findByRole("link", { name: "Maya" })).toBeTruthy();
  const filter = screen.getByRole("combobox", { name: "Status" });

  fireEvent.change(filter, { target: { value: "draft" } });

  expect(screen.queryByRole("link", { name: "Maya" })).toBeNull();
  expect(screen.getByText("No character has this status.")).toBeTruthy();
  cleanup();

  fakeApi(answers([PEOPLE]));
  render(<SpaceScreen id={ID} />);
  expect(await screen.findByRole("link", { name: "Maya" })).toBeTruthy();
  expect(screen.queryByRole("combobox", { name: "Status" })).toBeNull();
});
