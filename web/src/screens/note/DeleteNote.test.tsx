import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { setOwner, unsentOf } from "../../shared/unsentStore";
import { fakeApi } from "../../test/fakeApi";
import { DeleteNote } from "./DeleteNote";
import { forgetSavers, saverFor } from "./savers";

const NOTE = "11111111-1111-4111-8111-111111111111";
const BASE = "22222222-2222-4222-8222-222222222222";
const SAM = "sam@example.com";

afterEach(() => {
  cleanup();
  forgetSavers();
});

async function confirm() {
  render(<DeleteNote noteId={NOTE} />);
  fireEvent.click(screen.getByRole("button", { name: "Delete note" }));
  expect(screen.getByText("This cannot be undone.")).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: "Delete for good" }));
  await Promise.resolve();
}

/** A change that could not be sent, as when writing with no connection. */
async function writeUnsent() {
  setOwner(SAM);
  const saver = saverFor(NOTE, BASE);
  saver.changed({ textContent: "a", toJSON: () => ({ type: "doc" }) });
  await saver.finish();
  return saver;
}

test("changes still waiting are dropped with the note", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {};
  const sent = fakeApi(answers);
  const saver = await writeUnsent();
  expect(unsentOf(SAM)).toHaveLength(1);
  answers[`DELETE /notes/${NOTE}`] = { status: 204 };

  await confirm();

  await vi.waitFor(() => {
    expect(unsentOf(SAM)).toEqual([]);
  });
  const before = sent.length;
  saver.changed({ textContent: "ab", toJSON: () => ({ type: "doc" }) });
  await saver.finish();
  expect(sent).toHaveLength(before);
  expect(unsentOf(SAM)).toEqual([]);
});

test("if nothing answers, the note and its changes are kept", async () => {
  fakeApi({});
  await writeUnsent();

  await confirm();

  expect(await screen.findByRole("alert")).toBeDefined();
  expect(unsentOf(SAM)).toHaveLength(1);
});

test("a journal page is named by its date before it is deleted", () => {
  render(<DeleteNote noteId={NOTE} day="Sunday, 27 December 2026" />);
  fireEvent.click(screen.getByRole("button", { name: "Delete page" }));

  expect(
    screen.getByRole("heading", {
      name: "Delete the journal page of Sunday, 27 December 2026?",
    }),
  ).toBeDefined();
  expect(screen.getByText("This cannot be undone.")).toBeDefined();
  expect(screen.getByText(/Opening that day again/)).toBeDefined();
});
