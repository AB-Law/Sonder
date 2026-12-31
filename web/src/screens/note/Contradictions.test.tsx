import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { Contradictions } from "./Contradictions";

const FOUND = {
  contradiction_id: "c1",
  reason: "He is dead, and he speaks.",
  here: { note_id: "n1", passage_id: "p1", quote: "Keep walking" },
  there: { note_id: "n2", passage_id: "p2", quote: "The minister was dead" },
  level: "cloud_allowed",
  other_name: "After the order",
  space_ids: ["s1"],
};
const LIST = "/notes/n1/contradictions";
const DISMISSAL = "/contradictions/c1/dismissal";
const PUT = "PUT /spaces/s1/notes/n1/status";

afterEach(cleanup);

function ok(body: unknown) {
  return { status: 200, body };
}

function press(name: string) {
  fireEvent.click(screen.getByRole("button", { name }));
}

test("shows both quotes, and can be dismissed and taken back", async () => {
  const sent = fakeApi({
    [LIST]: ok([FOUND]),
    [`POST ${DISMISSAL}`]: { status: 204 },
    [`DELETE ${DISMISSAL}`]: { status: 204 },
  });
  render(<Contradictions noteId="n1" />);
  expect(await screen.findByText("“The minister was dead”")).toBeDefined();
  expect(screen.getByRole("link", { name: "After the order" })).toBeDefined();

  press("Not a contradiction");
  expect(await screen.findByText(/will not ask about/)).toBeDefined();
  expect(screen.queryByRole("complementary")).toBeNull();

  press("Undo");
  expect(await screen.findByRole("complementary")).toBeDefined();
  expect(sent.map((one) => one.method)).toContain("DELETE");
});

test("makes the note a draft, and canon again on undo", async () => {
  const sent = fakeApi({ [LIST]: ok([FOUND]), [PUT]: { status: 204 } });
  render(<Contradictions noteId="n1" />);
  await screen.findByRole("complementary");

  press("Make this note a draft");
  expect(await screen.findByText("This note is now a draft.")).toBeDefined();
  press("Undo");
  await screen.findByRole("complementary");

  const chosen = sent.filter((one) => one.method === "PUT");
  expect(chosen.map((one) => one.body)).toEqual([
    JSON.stringify({ status: "draft" }),
    JSON.stringify({ status: "canon" }),
  ]);
});

test("says so when an answer is not saved", async () => {
  fakeApi({ [LIST]: ok([FOUND]), [`POST ${DISMISSAL}`]: "down" });
  render(<Contradictions noteId="n1" />);
  await screen.findByRole("complementary");

  press("Not a contradiction");

  expect((await screen.findByRole("alert")).textContent).toContain("not saved");
});
