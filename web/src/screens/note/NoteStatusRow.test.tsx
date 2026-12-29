import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { announceSpacesChanged } from "../../shared/spacesChanged";
import { fakeApi } from "../../test/fakeApi";
import { NoteStatusRow } from "./NoteStatusRow";

const STORY = { space_id: "s1", space_name: "The Salt Road", status: "draft" };
const PUT = "PUT /spaces/s1/notes/n1/status";

afterEach(cleanup);

function ok(body: unknown) {
  return { status: 200, body };
}

test("changes the status and says what it means", async () => {
  const sent = fakeApi({
    "/notes/n1/statuses": ok([STORY]),
    [PUT]: { status: 204 },
  });
  render(<NoteStatusRow noteId="n1" />);
  const list = await screen.findByRole("combobox", { name: "Status" });

  fireEvent.change(list, { target: { value: "canon" } });

  expect(await screen.findByText(/This is how it is/)).toBeDefined();
  expect(sent.at(-1)?.body).toBe(JSON.stringify({ status: "canon" }));
});

test("says so and keeps the old one when it is not saved", async () => {
  fakeApi({ "/notes/n1/statuses": ok([STORY]), [PUT]: "down" });
  render(<NoteStatusRow noteId="n1" />);
  const list = await screen.findByRole("combobox", { name: "Status" });

  fireEvent.change(list, { target: { value: "canon" } });

  expect((await screen.findByRole("alert")).textContent).toContain("not saved");
  expect(screen.getByText("Still being tried out.")).toBeDefined();
});

test("shows nothing without labels, until the note joins a labelled space", async () => {
  fakeApi({ "/notes/n1/statuses": ok([]) });
  render(<NoteStatusRow noteId="n1" />);
  expect(screen.queryByRole("combobox")).toBeNull();

  fakeApi({ "/notes/n1/statuses": ok([STORY]) });
  announceSpacesChanged();

  expect(await screen.findByRole("combobox")).toBeDefined();
});
