import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, beforeAll, expect, test, vi } from "vitest";

import { fakeApi } from "../../../test/fakeApi";
import { TimelineScreen } from "./TimelineScreen";

const ID = "11111111-1111-4111-8111-111111111111";
const SPACE = {
  id: ID,
  name: "The Salt Road",
  template: "story",
  switches: { status: false, timeline: true },
  blocks: [],
  kept_separate: false,
};
const COUP = {
  id: "22222222-2222-4222-8222-222222222222",
  name: "The coup",
  date: "1912-10-14",
  placement: null,
  note: null,
};
const MARCH = {
  id: "33333333-3333-4333-8333-333333333333",
  name: "The winter march",
  date: null,
  placement: {
    side: "after",
    anchor_id: COUP.id,
    words: "the winter after the coup",
  },
  note: null,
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

function answers(events: object[]) {
  return {
    [`GET /spaces/${ID}`]: { status: 200, body: SPACE },
    [`GET /spaces/${ID}/timeline`]: { status: 200, body: events },
    [`/spaces/${ID}/notes`]: { status: 200, body: [] },
  };
}

function button(name: string) {
  return screen.getByRole("button", { name });
}

function type(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

function alerted() {
  return screen.getByRole("alert").textContent;
}

test("lists events with a date or the writer's own words", async () => {
  fakeApi(answers([COUP, MARCH]));
  render(<TimelineScreen id={ID} />);
  expect(await screen.findByText("14 October 1912")).toBeTruthy();
  expect(screen.getByText("“the winter after the coup”")).toBeTruthy();
  expect(screen.getByText("After The coup · no date")).toBeTruthy();
});

test("an empty timeline takes its first event, with a date", async () => {
  // Saving is not answered, so what was sent can be read.
  const sent = fakeApi(answers([]));
  render(<TimelineScreen id={ID} />);
  expect(await screen.findByText("No events yet")).toBeTruthy();
  fireEvent.click(button("Add event"));
  type("Name", "The coup");
  type("Date", "30 February 1912");
  fireEvent.click(button("Save"));
  await waitFor(() => {
    expect(alerted()).toContain("Write a date");
  });
  type("Date", "14 October 1912");
  fireEvent.click(button("Save"));
  await waitFor(() => {
    expect(alerted()).toContain("not saved");
  });
  const [first] = sent.filter((each) => each.method === "PUT");
  expect(first?.body).toBe(
    JSON.stringify({ name: "The coup", note_id: null, date: "1912-10-14" }),
  );
});

test("refuses a circle, and removing an event others sit by", async () => {
  const sent = fakeApi(answers([COUP, MARCH]));
  render(<TimelineScreen id={ID} />);
  fireEvent.click(
    await screen.findByRole("button", {
      name: "Change when The coup happens",
    }),
  );
  fireEvent.click(screen.getByLabelText("Before or after another event"));
  fireEvent.click(button("Save"));
  await waitFor(() => {
    expect(alerted()).toContain(
      "“The winter march” is already placed by way of “The coup”",
    );
  });
  fireEvent.click(button("Remove event"));
  await waitFor(() => {
    expect(alerted()).toContain("Move “The winter march” first");
  });
  expect(sent.every((each) => each.method === "GET")).toBe(true);
});

test("removes an event, and the keyboard goes to Add event", async () => {
  fakeApi({
    ...answers([COUP, MARCH]),
    [`DELETE /spaces/${ID}/timeline/${MARCH.id}`]: { status: 204 },
  });
  render(<TimelineScreen id={ID} />);
  fireEvent.click(
    await screen.findByRole("button", {
      name: "Change when The winter march happens",
    }),
  );
  fireEvent.click(button("Remove event"));
  await waitFor(() => {
    expect(document.activeElement).toBe(button("Add event"));
  });
  expect(screen.queryByText("The winter march")).toBeNull();
});

test("changes nothing while offline", async () => {
  vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);
  fakeApi(answers([COUP]));
  render(<TimelineScreen id={ID} />);
  fireEvent.click(await screen.findByRole("button", { name: "Add event" }));
  expect(screen.queryByRole("dialog")).toBeNull();
});

test("says when the timeline is off, or did not open", async () => {
  const off = { ...SPACE, switches: { status: false, timeline: false } };
  fakeApi({
    ...answers([]),
    [`GET /spaces/${ID}`]: { status: 200, body: off },
  });
  render(<TimelineScreen id={ID} />);
  expect(await screen.findByText(/timeline is off/)).toBeTruthy();
  cleanup();

  fakeApi({});
  render(<TimelineScreen id={ID} />);
  expect((await screen.findByRole("alert")).textContent).toContain(
    "did not open",
  );
});

test("opens a new form even before the last one has said it closed", async () => {
  // A browser says a dialog closed a moment after it has.
  const closing: HTMLDialogElement[] = [];
  const atOnce = Object.getOwnPropertyDescriptor(
    HTMLDialogElement.prototype,
    "close",
  );
  HTMLDialogElement.prototype.close = function () {
    this.open = false;
    closing.push(this);
  };
  fakeApi({
    ...answers([COUP]),
    [`DELETE /spaces/${ID}/timeline/${COUP.id}`]: { status: 204 },
  });
  render(<TimelineScreen id={ID} />);
  fireEvent.click(
    await screen.findByRole("button", {
      name: "Change when The coup happens",
    }),
  );
  fireEvent.click(button("Cancel"));
  fireEvent.click(button("Change when The coup happens"));
  closing.forEach((dialog) => dialog.dispatchEvent(new Event("close")));

  expect(screen.getByRole("dialog")).toBeTruthy();
  Object.defineProperty(HTMLDialogElement.prototype, "close", atOnce ?? {});
});
