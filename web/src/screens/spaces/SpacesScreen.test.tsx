import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, beforeAll, expect, test, vi } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { SpacesScreen } from "./SpacesScreen";

const SALT = {
  id: "11111111-1111-4111-8111-111111111111",
  name: "The Salt Road",
  template: "story",
  switches: { status: false, timeline: false },
  blocks: [],
  kept_separate: true,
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

function answers(spaces: object[]) {
  const summaries = spaces.map((space) => ({
    space,
    notes: 1,
    contents: [{ type_name: "Character", count: 1 }],
    latest: ["Maya"],
    edited_at: null,
  }));
  return { "GET /space-summaries": { status: 200, body: summaries } };
}

function newSpace() {
  return screen.findByRole("button", { name: "New space" });
}

function createButton() {
  return screen.getByRole("button", { name: "Create space" });
}

test("says it is loading", () => {
  fakeApi({ "GET /space-summaries": "never" });
  render(<SpacesScreen />);
  expect(screen.getByText("Loading the spaces…")).toBeTruthy();
});

test("lists a space with what is in it", async () => {
  fakeApi(answers([SALT]));
  render(<SpacesScreen />);
  const row = await screen.findByRole("listitem");
  expect(row.textContent).toBe(
    "The Salt RoadStory · Kept separate · 1 noteCharacter 1Latest: Maya",
  );
});

test("offers to try again when the list does not open", async () => {
  fakeApi({ "GET /space-summaries": "down" });
  render(<SpacesScreen />);
  expect((await screen.findByRole("alert")).textContent).toContain(
    "Spaces did not open",
  );
  fakeApi(answers([]));
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("No spaces yet")).toBeTruthy();
});

test("sets up a space the writer's own way and goes to its row", async () => {
  const made = { ...SALT, name: "Trip", template: "blank" };
  const sent = fakeApi({
    ...answers([]),
    "POST /spaces": { status: 201, body: made },
  });
  render(<SpacesScreen />);
  fireEvent.click(await newSpace());
  fireEvent.change(screen.getByLabelText("Name"), {
    target: { value: " Trip " },
  });
  fireEvent.change(screen.getByLabelText("What are you building?"), {
    target: { value: "A week by the sea." },
  });
  const kind = screen.getByLabelText("What goes in it?");
  for (const typed of ["Day", "day", "Hotel"]) {
    fireEvent.change(kind, { target: { value: typed } });
    fireEvent.keyDown(kind, { key: "Enter" });
  }
  fireEvent.click(screen.getByRole("button", { name: "Remove Hotel" }));
  // Still in its box when the form is sent, and meant all the same.
  fireEvent.change(kind, { target: { value: "Idea" } });
  fireEvent.click(screen.getByRole("switch", { name: "Timeline" }));
  fireEvent.click(createButton());

  // The form lists its kinds too, so the row is found by its link.
  const link = await screen.findByRole("link", { name: "Trip" });
  const row = link.closest("li");
  await waitFor(() => {
    expect(document.activeElement).toBe(row);
  });
  const post = sent.find((each) => each.method === "POST");
  expect(JSON.parse(post?.body ?? "")).toMatchObject({
    name: "Trip",
    template: "blank",
    description: "A week by the sea.",
    kinds: ["Day", "Idea"],
    keep_separate: false,
    switches: { status: false, timeline: true },
  });
});

test("asks for a name, and keeps the form when it is not made", async () => {
  const sent = fakeApi({ ...answers([]), "POST /spaces": "down" });
  render(<SpacesScreen />);
  fireEvent.click(await newSpace());
  fireEvent.click(createButton());
  expect((await screen.findByRole("alert")).textContent).toContain("name");

  fireEvent.change(screen.getByLabelText("Name"), {
    target: { value: "Trip" },
  });
  fireEvent.click(createButton());
  expect(await screen.findByText(/could not be made/)).toBeTruthy();
  fireEvent.click(createButton());
  await waitFor(() => {
    expect(sent.filter((each) => each.method === "POST")).toHaveLength(2);
  });
  const [first, second] = sent.filter((each) => each.method === "POST");
  expect(second?.body).toBe(first?.body);
});

test("makes nothing while offline", async () => {
  vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);
  fakeApi(answers([]));
  render(<SpacesScreen />);
  fireEvent.click(await newSpace());
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(screen.getByText(/Sonder is offline/)).toBeTruthy();
});
