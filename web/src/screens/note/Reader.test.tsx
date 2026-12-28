import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeAll, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { Reader } from "./Reader";

const PRIVACY = "/notes/n1/privacy";

// The test page has no dialogs of its own.
beforeAll(() => {
  HTMLDialogElement.prototype.showModal = function showModal() {
    this.open = true;
  };
  HTMLDialogElement.prototype.close = function close() {
    this.open = false;
    this.dispatchEvent(new Event("close"));
  };
});
afterEach(cleanup);

function told(level: string, extra: object = {}) {
  const body = {
    setting: "default",
    level,
    place: "note",
    held_back: [],
    ...extra,
  };
  return { status: 200, body };
}

async function open(level: string, extra: object = {}) {
  const sent = fakeApi({
    [`GET ${PRIVACY}`]: told(level, extra),
    [`PUT ${PRIVACY}`]: told("cloud_allowed", {
      ...extra,
      setting: "cloud_allowed",
    }),
  });
  render(<Reader noteId="n1" />);
  fireEvent.click(await screen.findByRole("button", { name: "Change" }));
  return sent;
}

function pick(name: RegExp) {
  fireEvent.click(screen.getByRole("radio", { name }));
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
}

function puts(sent: ReturnType<typeof fakeApi>) {
  return sent.filter(({ method }) => method === "PUT").map(({ body }) => body);
}

test("it says who may read a journal page, and why", async () => {
  await open("local_only", { place: "journal" });

  expect(screen.getByText("The usual rule for a journal page.")).toBeDefined();
});

test("allowing the cloud warns first, and can be refused", async () => {
  const sent = await open("local_only", { place: "journal" });
  pick(/Cloud AI allowed/);

  const warning = await screen.findByRole("alertdialog");
  expect(warning.textContent).toContain("this journal page");
  fireEvent.click(screen.getByRole("button", { name: "Keep it private" }));

  expect(screen.queryByRole("alertdialog")).toBeNull();
  expect(puts(sent)).toEqual([]);
});

test("after the warning the choice is stored and said", async () => {
  const sent = await open("local_only", { place: "journal" });
  pick(/Cloud AI allowed/);
  fireEvent.click(
    await screen.findByRole("button", { name: "Allow cloud AI" }),
  );

  expect(
    await screen.findByText("You allowed it for this page."),
  ).toBeDefined();
  expect(screen.getByText("Saved")).toBeDefined();
  expect(puts(sent)).toEqual(['{"setting":"cloud_allowed"}']);
});

test("withdrawing from a journal page goes back to the usual rule", async () => {
  const sent = await open("cloud_allowed", { place: "journal" });
  pick(/Local AI only/);

  await screen.findByText("Saved");
  expect(puts(sent)).toEqual(['{"setting":"default"}']);
});

test("an Inbox thought keeps the choice, so sorting cannot open it", async () => {
  const sent = await open("cloud_allowed", { place: "inbox" });
  pick(/Local AI only/);

  await screen.findByText("Saved");
  expect(puts(sent)).toEqual(['{"setting":"local_only"}']);
});

test("closing without saving changes nothing", async () => {
  const sent = await open("cloud_allowed");
  fireEvent.click(screen.getByRole("radio", { name: /No AI/ }));
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));

  expect(screen.queryByRole("dialog")).toBeNull();
  expect(puts(sent)).toEqual([]);
});

test("paragraphs held back for a link are said", async () => {
  await open("cloud_allowed", { held_back: ["p1", "p2"] });

  expect(screen.getByText(/2 paragraphs stay on this computer/)).toBeDefined();
});

test("when nothing answers it says so, and can try again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {};
  fakeApi(answers);
  render(<Reader noteId="n1" />);
  const again = await screen.findByRole("button", { name: "Try again" });

  answers[PRIVACY] = told("no_ai", { setting: "no_ai" });
  fireEvent.click(again);

  expect(await screen.findByText("You chose this.")).toBeDefined();
});
