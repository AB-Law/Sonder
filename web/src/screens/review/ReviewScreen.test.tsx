import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, beforeAll, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { ReviewScreen } from "./ReviewScreen";

const ID = "11111111-1111-4111-8111-111111111111";
const NOTE = "22222222-2222-4222-8222-222222222222";
const ADA = {
  suggestion_id: ID,
  about: "items",
  kind: "person",
  world_id: "00000000-0000-0000-0000-000000000000",
  world_name: "",
  private: false,
  mentions: 4,
  first: {
    name: "Ada Okafor",
    notes: 3,
    quote: "Ada Okafor says so.",
    note_id: NOTE,
    note_name: "Rivers",
  },
  second: {
    name: "Ada",
    notes: 1,
    quote: "Ada walked me down the road.",
    note_id: NOTE,
    note_name: "Monday",
  },
};
const APPROVE = `POST /found/questions/${ID}/approve`;
const REJECT = `POST /found/questions/${ID}/reject`;
const TAKE_BACK = `POST /found/questions/${ID}/take-back`;

// jsdom has the element but not the calls that open and close it.
beforeAll(() => {
  HTMLDialogElement.prototype.showModal = function showModal() {
    this.open = true;
  };
  HTMLDialogElement.prototype.close = function close() {
    this.open = false;
  };
});

afterEach(cleanup);

function answers(waiting: unknown[] = [ADA], decided: unknown[] = []) {
  return {
    "GET /review": { status: 200, body: { waiting, decided } },
    [APPROVE]: { status: 204 },
    [REJECT]: { status: 204 },
    [TAKE_BACK]: { status: 204 },
  };
}

async function open(waiting?: unknown[]) {
  const api = fakeApi(answers(waiting));
  render(<ReviewScreen />);
  await screen.findByRole("button", { name: /To decide/ });
  return api;
}

function press(key: string, on: Element = document.body) {
  fireEvent.keyDown(on, { key });
}

test("says so when there is nothing to decide", async () => {
  await open([]);
  expect(screen.getByText("Nothing to decide")).toBeDefined();
  expect(screen.getByRole("button", { name: "To decide (0)" })).toBeDefined();
});

test("shows both sources and what a yes would do", async () => {
  await open();
  expect(screen.getByText("Are these the same person?")).toBeDefined();
  expect(screen.getByRole("link", { name: "Rivers" })).toBeDefined();
  expect(screen.getByRole("link", { name: "Monday" })).toBeDefined();
  expect(
    screen.getByText(/one person, “Ada Okafor”, with all 4/),
  ).toBeDefined();
});

test("says why AI asks, where that is known", async () => {
  await open([{ ...ADA, reason: "Both are tied to the market road." }]);
  expect(screen.getByText("Both are tied to the market road.")).toBeDefined();
});

test("A approves, and U takes it back", async () => {
  await open();
  press("a");
  expect(await screen.findByText("Approved.")).toBeDefined();

  press("u");

  await waitFor(() => {
    expect(screen.queryByText("Approved.")).toBeNull();
  });
});

test("R rejects and E opens the form", async () => {
  await open();
  press("e");
  expect(screen.getByText("Which name should stay?")).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));

  press("r");

  expect(await screen.findByText(/AI will not ask this again/)).toBeDefined();
});

test("the four keys do nothing while typing in a field", async () => {
  await open();
  const fields = ["input", "textarea", "select"].map((tag) =>
    document.body.appendChild(document.createElement(tag)),
  );

  for (const field of fields) {
    for (const key of ["a", "r", "e", "u"]) {
      press(key, field);
    }
    field.remove();
  }

  expect(screen.queryByText("Which name should stay?")).toBeNull();
  expect(screen.queryByText("Approved.")).toBeNull();
  expect(screen.queryByText(/AI will not ask/)).toBeNull();
});

/** Presses the key in the same moment as the words reach the page. */
function pressOnceShown(words: string, key: string) {
  return new Promise<void>((resolve) => {
    const observer = new MutationObserver(() => {
      if (screen.queryByText(words)) {
        observer.disconnect();
        // Not fireEvent, which would let React catch up first.
        document.body.dispatchEvent(
          new KeyboardEvent("keydown", { key, bubbles: true }),
        );
        resolve();
      }
    });
    observer.observe(document.body, { childList: true, subtree: true });
  });
}

test("a key works as soon as the question is shown", async () => {
  fakeApi(answers());
  const pressed = pressOnceShown("Are these the same person?", "e");
  render(<ReviewScreen />);
  await pressed;

  expect(await screen.findByText("Which name should stay?")).toBeDefined();
});

test("U works as soon as the answer is shown", async () => {
  const api = await open();
  const pressed = pressOnceShown("Approved.", "u");
  press("a");
  await pressed;

  await waitFor(() => {
    expect(api.map((one) => one.path)).toContain(TAKE_BACK.split(" ")[1]);
  });
});

test("skipping puts a question at the back", async () => {
  const other = {
    ...ADA,
    suggestion_id: NOTE,
    kind: "place",
  };
  await open([ADA, other]);

  fireEvent.click(screen.getByRole("button", { name: "Skip for now" }));

  expect(screen.getByText("Are these the same place?")).toBeDefined();
});

test("offers to try again when the queue does not open", async () => {
  fakeApi({});
  render(<ReviewScreen />);
  expect(
    await screen.findByRole("button", { name: "Try again" }),
  ).toBeDefined();
});

test("a merge under Decided can be split apart", async () => {
  fakeApi({
    ...answers(
      [],
      [
        {
          id: ID,
          outcome: "merged",
          name: "R. Lane",
          other_name: "Rosa Lane",
          decided_at: "2026-12-27T10:00:00Z",
        },
      ],
    ),
  });
  render(<ReviewScreen />);
  fireEvent.click(await screen.findByRole("button", { name: "Decided" }));

  fireEvent.click(screen.getByRole("button", { name: /^Split apart/ }));

  expect(await screen.findByText(/Every mention is back/)).toBeDefined();
});
