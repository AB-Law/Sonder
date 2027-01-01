import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { matching } from "../../test/browser";
import { DayEditor } from "../note/DayEditor";
import { TodayScreen } from "./TodayScreen";

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date("2027-01-20T11:00:00Z"));
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  window.history.replaceState(null, "", "/");
});

const WRITE = {
  id: "33333333-3333-4333-8333-333333333333",
  day: "2027-01-22",
  starts: "09:00:00",
  ends: "11:00:00",
  title: "Write",
};

function answers(shown: boolean): Parameters<typeof fakeApi>[0] {
  return {
    "/schedule": { status: 200, body: { shown, entries: [WRITE] } },
    "/daily-pages/previews": {
      status: 200,
      body: { days: [{ day: "2027-01-19", line: "Found the old map." }] },
    },
  };
}

function open(path: string, day: string) {
  window.history.replaceState(null, "", path);
  render(<TodayScreen asked={day} timeZone="UTC" Editor={DayEditor} />);
}

function button(name: string) {
  return screen.getByRole<HTMLButtonElement>("button", { name });
}

test("a month shows how written days begin and what is planned", async () => {
  fakeApi(answers(true));
  open("/today/month/2027-01-20", "2027-01-20");

  const written = await screen.findByRole("button", {
    name: "Tuesday 19 January, has writing",
  });
  expect(written.textContent).toContain("Found the old map.");
  expect(button("Friday 22 January, 1 entry").textContent).toContain("Write");
  fireEvent.click(button("Next month"));
  expect(window.location.pathname).toBe("/today/month/2027-02-01");
  fireEvent.click(button("Week"));
  expect(window.location.pathname).toBe("/today/week/2027-01-20");
});

test("with the schedule off, no entry shows", async () => {
  fakeApi(answers(false));
  open("/today/week/2027-01-20", "2027-01-20");

  await screen.findByText("Found the old map.");
  expect(screen.queryByText("Write")).toBeNull();
  expect(button("Schedule: Off").getAttribute("aria-pressed")).toBe("false");
});

test("turning the schedule on is saved", async () => {
  const sent = fakeApi({
    ...answers(false),
    "PUT /schedule/shown": { status: 204 },
  });
  open("/today/week/2027-01-20", "2027-01-20");
  await screen.findByText("Found the old map.");

  fireEvent.click(button("Schedule: Off"));

  expect(button("Schedule: On")).toBeDefined();
  await vi.waitFor(() => {
    expect(sent.find(({ method }) => method === "PUT")?.body).toBe(
      '{"shown":true}',
    );
  });
});

test("an entry is added to a day, and refused if it ends first", async () => {
  const sent = fakeApi(answers(true));
  open("/today/week/2027-01-20", "2027-01-20");
  fireEvent.click(
    await screen.findByRole("button", { name: "Add to Thursday 21" }),
  );

  const title = screen.getByRole("textbox", { name: "Title" });
  fireEvent.change(title, { target: { value: "Call the museum" } });
  const to = screen.getByLabelText("To");
  fireEvent.change(to, { target: { value: "08:00" } });
  fireEvent.click(button("Save"));
  expect((await screen.findByRole("alert")).textContent).toContain(
    "end after it starts",
  );
  fireEvent.change(to, { target: { value: "09:30" } });
  fireEvent.click(button("Save"));

  await vi.waitFor(() => {
    const put = sent.find(({ method }) => method === "PUT");
    expect(put?.body).toContain('"day":"2027-01-21"');
    expect(put?.body).toContain('"ends":"09:30"');
  });
});

test("a day ahead has its schedule, and no journal yet", async () => {
  const sent = fakeApi(answers(true));
  open("/today/2027-01-22", "2027-01-22");

  expect(
    await screen.findByRole("button", { name: "Write, 09:00 to 11:00" }),
  ).toBeDefined();
  expect(screen.getByText("The journal opens on the day.")).toBeDefined();
  expect(sent.some(({ path }) => path === "/daily-pages/2027-01-22")).toBe(
    false,
  );
});

test("a phone shows the week as a list", async () => {
  matching.add("(max-width: 720px)");
  fakeApi(answers(true));
  open("/today/week/2027-01-20", "2027-01-20");

  expect(
    await screen.findByRole("button", { name: "Friday 22 January, 1 entry" }),
  ).toBeDefined();
  fireEvent.click(button("Calendar options"));
  expect(button("Schedule: On")).toBeDefined();
});
