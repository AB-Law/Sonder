/** Links both ways on the map, and where each came from. */
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { fakeApi } from "../../../test/fakeApi";
import { SHOW_PARAGRAPH } from "../showParagraph";
import { NoteMap } from "./NoteMap";

afterEach(() => {
  cleanup();
  window.history.pushState(null, "", "/");
});

const MADE = "2026-12-01T10:00:00Z";

function link(id: string, from: string, to: string, more = {}) {
  return {
    id,
    from_note_id: from,
    to_note_id: to,
    kind: "relates_to",
    passage_id: null,
    origin: "you",
    review_state: "accepted",
    created_at: MADE,
    ...more,
  };
}

/** A link from a note called `name`. `text` is its paragraph, if it has one. */
function into(from: string, name: string, more = {}, text?: string) {
  return {
    link: link("in", from, "n1", more),
    source_name: name,
    passage_text: text ?? null,
    source_is_journal: false,
    source_edited_at: MADE,
  };
}

const out = (id: string, to: string, name: string, more = {}) => ({
  link: link(id, "n1", to, more),
  target_name: name,
});

interface Stored {
  outgoing?: unknown[];
  incoming?: unknown[];
}

async function open({ outgoing = [], incoming = [] }: Stored) {
  const paragraphs = [
    { id: "p1", text: "Why cities" },
    { id: "p2", text: "Old news. The map shows Rivers under roads." },
  ];
  const ok = (body: unknown) => ({ status: 200, body });
  const sent = fakeApi({
    "/notes/n1": ok({ paragraphs }),
    "/notes/n1/links": ok(outgoing),
    "/notes/n1/backlinks": ok(incoming),
    "/notes/n1/map": ok([]),
    "DELETE /links/in": { status: 204 },
  });
  render(<NoteMap noteId="n1" />);
  await screen.findByRole("button", { name: "List" });
  return sent;
}

function press(name: string | RegExp) {
  fireEvent.click(screen.getByRole("button", { name }));
}

function panel() {
  return screen.getByRole("region", { name: "Link" }).textContent;
}

test("links coming in are drawn and listed apart from those going out", async () => {
  await open({
    outgoing: [out("out", "n2", "Rivers")],
    incoming: [into("n3", "Canal", { kind: "causes" })],
  });

  expect(screen.getByRole("button", { name: "Canal" })).toBeDefined();
  press("List");

  const from = screen.getByRole("list", { name: "From this note" });
  const to = screen.getByRole("list", { name: "To this note" });
  expect(from.textContent).toBe("Why cities relates to Rivers · yours");
  expect(to.textContent).toBe("Canal causes Why cities · yours");
});

test("your link in the text opens its sentence", async () => {
  const shown = vi.fn();
  window.addEventListener(SHOW_PARAGRAPH, shown);
  await open({
    outgoing: [out("out", "n2", "Rivers", { passage_id: "p2" })],
  });

  press(/relates to Rivers, show source/);
  expect(panel()).toContain("You made this link.");
  expect(panel()).toContain("“The map shows Rivers under roads.”");
  expect(panel()).not.toContain("Old news");
  press("Open the sentence");

  expect(window.location.pathname).toBe("/notes/n1");
  expect(shown).toHaveBeenCalledOnce();
  window.removeEventListener(SHOW_PARAGRAPH, shown);
});

test("a sentence in another note opens that note at its paragraph", async () => {
  const text = "This walk is about Why cities.";
  await open({
    incoming: [into("n3", "Canal", { passage_id: "q1" }, text)],
  });

  press(/Canal relates to Why cities, show source/);
  expect(panel()).toContain("In Canal");
  press("Open the sentence");

  expect(window.location.pathname).toBe("/notes/n3");
  expect(window.location.hash).toBe("#paragraph-q1");
});

test("a link with no sentence says you made it", async () => {
  await open({ incoming: [into("n3", "Canal")] });

  press(/Canal relates to Why cities/);

  expect(panel()).toContain("You made this link.");
  expect(panel()).toContain("It has no sentence");
});

test("an AI link whose paragraph is gone says so, and can be removed", async () => {
  const gone = { origin: "ai", passage_id: "old" };
  const sent = await open({
    incoming: [into("n3", "Canal", gone)],
  });

  press(/AI link: Canal relates to/);
  expect(panel()).toContain("AI made this link.");
  expect(panel()).toContain("has been removed");
  press("Remove link from Canal");

  await screen.findByText("Saved");
  expect(sent.some(({ method }) => method === "DELETE")).toBe(true);
  expect(screen.queryByRole("button", { name: "Canal" })).toBeNull();
});

test("Escape closes the link and goes back to its name", async () => {
  await open({ outgoing: [out("out", "n2", "Rivers")] });
  const name = screen.getByRole("button", { name: /relates to Rivers/ });

  fireEvent.click(name);
  const close = screen.getByRole("button", { name: "Close" });
  expect(document.activeElement).toBe(close);
  fireEvent.keyDown(close, { key: "Escape" });

  expect(screen.queryByRole("region", { name: "Link" })).toBeNull();
  expect(document.activeElement).toBe(name);
});

test("past 50 linked notes, the rest are in the list only", async () => {
  const many = Array.from({ length: 82 }, (_, at) =>
    out(`l${String(at)}`, `t${String(at)}`, `Note ${String(at)}`),
  );
  await open({ outgoing: many });

  expect(screen.getByText(/Showing 50 of 82 linked notes/)).toBeDefined();
  expect(screen.getAllByRole("button", { name: /^Note \d+$/ })).toHaveLength(
    50,
  );
  press("List");

  expect(screen.getAllByRole("listitem")).toHaveLength(82);
  expect(screen.queryByText(/Showing 50/)).toBeNull();
});
