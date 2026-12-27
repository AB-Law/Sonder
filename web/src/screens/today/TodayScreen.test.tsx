import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { DayEditor } from "../note/DayEditor";
import { TodayScreen } from "./TodayScreen";

const NOTE = "11111111-1111-4111-8111-111111111111";

beforeEach(() => {
  // Only the date is faked, so waiting for replies still works.
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date("2026-12-27T12:00:00Z"));
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  window.history.replaceState(null, "", "/");
});

function page(day: string, text = "") {
  const paragraph = {
    type: "paragraph",
    attrs: { id: "22222222-2222-4222-8222-222222222222" },
    ...(text && { content: [{ type: "text", text }] }),
  };
  const content = { type: "doc", content: [paragraph] };
  const version = { id: NOTE, note_id: NOTE, content };
  return { status: 200, body: { day, note: { version, paragraphs: [] } } };
}

function open(asked = "today") {
  render(<TodayScreen asked={asked} timeZone="UTC" Editor={DayEditor} />);
}

function heading() {
  return screen.getByRole("heading", { level: 1 }).textContent;
}

function button(name: string) {
  return screen.getByRole<HTMLButtonElement>("button", { name });
}

test("it says it is loading until the page arrives", () => {
  fakeApi({ "/daily-pages/today": "never", "/daily-pages": "never" });
  open();

  expect(screen.getByText("Loading the page")).toBeDefined();
  expect(heading()).toBe("Sunday, 27 December");
});

test("an empty page is ready to write on, with no day ahead", async () => {
  fakeApi({ "/daily-pages/today": page("2026-12-23") });
  vi.setSystemTime(new Date("2026-12-23T12:00:00Z"));
  open();

  const text = await screen.findByRole("textbox", { name: "Page text" });
  expect(text.textContent).toBe("");
  expect(button("Next day").disabled).toBe(true);
  expect(button("Thu 24 December").disabled).toBe(true);
});

test("when nothing answers it says so, and can try again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {
    "/daily-pages/today": "down",
  };
  fakeApi(answers);
  open();
  expect((await screen.findByRole("alert")).textContent).toContain(
    "did not open",
  );

  answers["/daily-pages/today"] = page("2026-12-27", "Rain.");
  fireEvent.click(button("Try again"));

  expect((await screen.findByRole("textbox")).textContent).toBe("Rain.");
});

test("with no time zone saved, it says where to choose one", async () => {
  fakeApi({ "/daily-pages/today": { status: 409 } });
  open();

  const link = await screen.findByRole("link", {
    name: "Choose your time zone",
  });
  expect(link.getAttribute("href")).toBe("#preferences");
});

test("another day of another year says its year and leads back", async () => {
  fakeApi({ "/daily-pages/2025-03-01": page("2025-03-01", "Old.") });
  open("2025-03-01");
  await screen.findByRole("textbox");

  expect(heading()).toBe("Saturday, 1 March 2025");
  fireEvent.click(button("Go to today"));
  expect(window.location.pathname).toBe("/today");
});

test("the arrows and the [ key move between days", async () => {
  fakeApi({ "/daily-pages/2026-12-20": page("2026-12-20") });
  open("2026-12-20");

  fireEvent.click(button("Previous day"));
  expect(window.location.pathname).toBe("/today/2026-12-19");
  fireEvent.keyDown(document.body, { key: "]" });
  expect(window.location.pathname).toBe("/today/2026-12-21");

  const text = await screen.findByRole("textbox");
  window.history.replaceState(null, "", "/");
  fireEvent.keyDown(text, { key: "[" });
  expect(window.location.pathname).toBe("/");
});

test("days with writing are marked, in the week and the calendar", async () => {
  fakeApi({
    "/daily-pages/today": page("2026-12-27"),
    "/daily-pages": { status: 200, body: { days: ["2026-12-23"] } },
  });
  open();

  expect(
    await screen.findByRole("button", {
      name: "Wed 23 December, has writing",
    }),
  ).toBeDefined();
  fireEvent.click(button("Pick a day, December"));
  await screen.findByRole("button", {
    name: "Wednesday, 23 December, has writing",
  });
  expect(document.activeElement).toBe(button("Sunday, 27 December"));

  fireEvent.keyDown(screen.getByRole("dialog"), { key: "Escape" });
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(document.activeElement).toBe(button("Pick a day, December"));
});

test("Escape in the text opens the toolbar and goes there", async () => {
  fakeApi({ "/daily-pages/today": page("2026-12-27") });
  open();
  const text = await screen.findByRole("textbox");
  expect(screen.queryByRole("toolbar")).toBeNull();

  fireEvent.keyDown(text, { key: "Escape" });

  expect(document.activeElement).toBe(
    screen.getByRole("combobox", { name: "Font" }),
  );
});
