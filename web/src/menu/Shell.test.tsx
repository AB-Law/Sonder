import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { placeOf } from "./places";
import { Shell } from "./Shell";

afterEach(() => {
  cleanup();
  window.localStorage.clear();
  window.history.replaceState(null, "", "/");
});

function show(open = vi.fn(), letter = true) {
  render(
    <Shell capture={{ open, letter }}>
      <main>A screen</main>
    </Shell>,
  );
}

/** jsdom has no screen sizes, so the side panel and the bar are both there. */
function menus() {
  const [side, bar] = screen.getAllByRole("navigation", { name: "Main" });
  if (!side || !bar) {
    throw new Error("Both menus should be there.");
  }
  return { side: within(side), bar: within(bar) };
}

function toggle() {
  return screen.getByRole("button", { name: "Menu" });
}

test("it lists only what exists", () => {
  show();
  const names = menus()
    .side.getAllByRole("link")
    .map((link) => link.querySelector("span")?.textContent ?? link.textContent);

  expect(names).toEqual([
    "Sonder",
    "Home",
    "Today",
    "Inbox",
    "Library",
    "Spaces",
    "Explore",
    "Review",
    "Search",
    "Assistant",
    "Settings",
  ]);
});

test("an item moves there and is marked", () => {
  show();
  const { side } = menus();
  const library = side.getByRole("link", { name: "Library" });
  expect(library.getAttribute("aria-current")).toBeNull();

  fireEvent.click(library);

  expect(window.location.hash).toBe("#library");
  expect(library.getAttribute("aria-current")).toBe("page");
});

test("a press meant for the browser is left to it", () => {
  show();
  const today = menus().side.getByRole("link", { name: "Today" });
  // jsdom cannot open tabs, so the default is stopped after the menu's turn.
  const stop = (event: Event) => {
    expect(event.defaultPrevented).toBe(false);
    event.preventDefault();
  };
  document.addEventListener("click", stop);

  fireEvent.click(today, { ctrlKey: true });
  document.removeEventListener("click", stop);

  expect(window.location.pathname).toBe("/");
});

test("hiding the panel is remembered", () => {
  show();
  fireEvent.click(toggle());

  expect(toggle().getAttribute("aria-expanded")).toBe("false");
  expect(screen.getAllByRole("navigation")).toHaveLength(1);
  cleanup();
  show();
  expect(toggle().getAttribute("aria-expanded")).toBe("false");

  fireEvent.click(toggle());
  expect(screen.getAllByRole("navigation")).toHaveLength(2);
});

test("Capture opens the box, and shows C only while it works", () => {
  const open = vi.fn();
  show(open, false);
  const { side, bar } = menus();

  fireEvent.click(side.getByRole("button", { name: "Capture" }));
  fireEvent.click(bar.getByRole("button", { name: "Capture" }));

  expect(open).toHaveBeenCalledTimes(2);
  expect(side.queryByText("C")).toBeNull();
});

test("More holds the rest, and Escape closes it", () => {
  show();
  const { bar } = menus();
  const more = bar.getByRole("button", { name: "More" });
  expect(bar.queryByRole("link", { name: "Settings" })).toBeNull();

  fireEvent.click(more);
  expect(bar.getByRole("link", { name: "Home" })).toBeDefined();
  fireEvent.keyDown(document, { key: "Escape" });

  expect(more.getAttribute("aria-expanded")).toBe("false");
  expect(document.activeElement).toBe(more);
});

test("More closes after a choice, and is marked for what it holds", () => {
  show();
  const { bar } = menus();
  const more = bar.getByRole("button", { name: "More" });
  fireEvent.click(more);

  fireEvent.click(bar.getByRole("link", { name: "Settings" }));

  expect(window.location.hash).toBe("#preferences");
  expect(more.getAttribute("aria-current")).toBe("true");
  expect(more.getAttribute("aria-expanded")).toBe("false");
});

test("each address belongs to one place", () => {
  expect(placeOf("/today/2026-12-20", "")).toBe("today");
  expect(placeOf("/", "#library/types")).toBe("library");
  expect(placeOf("/", "#library?order=title")).toBe("library");
  expect(placeOf("/", "#search")).toBe("search");
  expect(placeOf("/today", "#inbox")).toBe("inbox");
  expect(placeOf("/", "#preferences")).toBe("settings");
  expect(placeOf("/", "")).toBe("home");
  expect(placeOf("/notes/abc", "#paragraph-1")).toBeNull();
});

test("a phone reaches the Library through More", () => {
  show();
  const { bar } = menus();
  const more = bar.getByRole("button", { name: "More" });
  fireEvent.click(more);

  fireEvent.click(bar.getByRole("link", { name: "Library" }));

  expect(window.location.hash).toBe("#library");
  expect(more.getAttribute("aria-current")).toBe("true");
});
