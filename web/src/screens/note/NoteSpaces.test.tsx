import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { NoteSpaces } from "./NoteSpaces";

const CITY = { id: "c1", name: "City research", kept_separate: false };
const STORY = { id: "s1", name: "The Salt Road", kept_separate: true };
const ADD_CITY = "PUT /spaces/c1/notes/n1";
const ADD_STORY = "PUT /spaces/s1/notes/n1";

afterEach(cleanup);

function ok(body: unknown) {
  return { status: 200, body };
}

function answers(joined: (typeof CITY)[] = []) {
  return {
    "GET /spaces": ok([CITY, STORY]),
    "GET /notes/n1/spaces": ok(joined),
    [ADD_CITY]: { status: 204 },
    [ADD_STORY]: { status: 204 },
    "DELETE /spaces/s1/notes/n1": { status: 204 },
  };
}

async function pick(id: string) {
  const list = await screen.findByRole("combobox", { name: "Add to a space" });
  fireEvent.change(list, { target: { value: id } });
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
}

test("it says it is loading", () => {
  fakeApi({ "/spaces": "never", "/notes/n1/spaces": "never" });
  render(<NoteSpaces noteId="n1" />);

  expect(screen.getByText("Loading spaces…")).toBeDefined();
});

test("when nothing answers it says so, and can try again", async () => {
  fakeApi({});
  render(<NoteSpaces noteId="n1" />);
  const again = await screen.findByRole("button", { name: "Try again" });

  fakeApi({ ...answers(), "GET /spaces": ok([]) });
  fireEvent.click(again);

  expect(await screen.findByText("Make your first space")).toBeDefined();
});

test("adds the note to a space", async () => {
  fakeApi(answers());
  render(<NoteSpaces noteId="n1" />);

  await pick(CITY.id);

  await screen.findByRole("button", { name: "Remove from City research" });
  expect(screen.getByText("Saved")).toBeDefined();
});

test("asks before moving into a separate space, which then holds it alone", async () => {
  const sent = fakeApi(answers([CITY]));
  render(<NoteSpaces noteId="n1" />);

  await pick(STORY.id);
  expect(screen.getByText(/will leave City research/)).toBeDefined();
  expect(sent.filter(({ method }) => method === "PUT")).toEqual([]);
  fireEvent.click(screen.getByRole("button", { name: "Move note" }));

  await screen.findByText(/belongs only here/);
  expect(
    screen.queryByRole("button", { name: "Remove from City research" }),
  ).toBeNull();
  expect(screen.queryByRole("combobox")).toBeNull();
});

test("removes the note from a space", async () => {
  fakeApi(answers([STORY]));
  render(<NoteSpaces noteId="n1" />);

  fireEvent.click(
    await screen.findByRole("button", { name: "Remove from The Salt Road" }),
  );

  expect(await screen.findByText("Not in a space.")).toBeDefined();
});

test("says why a linked note cannot join", async () => {
  fakeApi({ ...answers(), [ADD_STORY]: { status: 409 } });
  render(<NoteSpaces noteId="n1" />);

  await pick(STORY.id);

  expect(await screen.findByText(/Remove those links first/)).toBeDefined();
});

const SUGGESTED = {
  "GET /notes/n1/space-suggestion": ok({ space: CITY }),
  "PUT /notes/n1/space-suggestion/c1/dismissed": { status: 204 },
};

test("accepting the suggested space adds the note to it", async () => {
  const sent = fakeApi({ ...answers(), ...SUGGESTED });
  render(<NoteSpaces noteId="n1" />);

  fireEvent.click(
    await screen.findByRole("button", { name: "Accept City research" }),
  );

  await screen.findByRole("button", { name: "Remove from City research" });
  expect(sent.some(({ path }) => path === "/spaces/c1/notes/n1")).toBe(true);
  expect(screen.queryByText(/Suggested space/)).toBeNull();
});

test("a dismissed suggestion goes, and nothing is moved", async () => {
  const sent = fakeApi({ ...answers(), ...SUGGESTED });
  render(<NoteSpaces noteId="n1" />);

  fireEvent.click(
    await screen.findByRole("button", { name: "Dismiss City research" }),
  );

  await vi.waitFor(() => {
    expect(screen.queryByText(/Suggested space/)).toBeNull();
  });
  expect(sent.filter(({ method }) => method === "PUT")).toEqual([
    expect.objectContaining({
      path: "/notes/n1/space-suggestion/c1/dismissed",
    }),
  ]);
});
