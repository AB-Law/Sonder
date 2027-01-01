import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../../test/fakeApi";
import { BinTab } from "./BinTab";

const LETTER = {
  id: "11111111-1111-4111-8111-111111111111",
  name: "The letter",
  deleted_at: "2027-01-01T10:00:00Z",
};

afterEach(cleanup);

function bin(notes: unknown[]) {
  return { status: 200, body: { notes, kept_days: 30 } };
}

test("a note is restored, and can be opened", async () => {
  fakeApi({
    "/bin": bin([LETTER]),
    [`POST /bin/${LETTER.id}/restore`]: {
      status: 200,
      body: { day_taken: false },
    },
  });
  render(<BinTab />);

  fireEvent.click(
    await screen.findByRole("button", { name: "Restore The letter" }),
  );

  const open = await screen.findByRole("link", { name: "Open it" });
  expect(open.getAttribute("href")).toBe(`/notes/${LETTER.id}`);
  expect(screen.getByText("The bin is empty.")).toBeDefined();
});

test("deleting for good asks first", async () => {
  const sent = fakeApi({
    "/bin": bin([LETTER]),
    [`DELETE /bin/${LETTER.id}`]: { status: 204 },
  });
  render(<BinTab />);

  fireEvent.click(
    await screen.findByRole("button", {
      name: "Delete The letter for good",
    }),
  );
  expect(sent.map((call) => call.method)).not.toContain("DELETE");
  fireEvent.click(screen.getByRole("button", { name: "Delete for good" }));

  expect(
    await screen.findByText("The letter is deleted for good."),
  ).toBeDefined();
});
