import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { matching, scrollIntoView } from "../../test/browser";
import { FrontPageScreen } from "./FrontPageScreen";

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

function note(name: RegExp) {
  return screen.queryByRole("button", { name });
}

function links(name: string) {
  return screen
    .queryAllByRole("link", { name })
    .map((link) => link.getAttribute("href"));
}

test("before there is an account, every way in creates it", () => {
  render(<FrontPageScreen hasAccount={false} />);

  expect(links("Create account")).toEqual(["#register"]);
  expect(links("Start writing")).toEqual(["#register"]);
  expect(links("Create your account")).toEqual(["#register"]);
  expect(links("Sign in")).toEqual([]);
});

test("once there is an account, it only offers to sign in", () => {
  render(<FrontPageScreen hasAccount />);

  expect(links("Sign in")).toEqual(["#sign-in", "#sign-in"]);
  expect(links("Open today’s page")).toEqual(["#sign-in"]);
  expect(screen.queryByRole("link", { name: /Create/ })).toBeNull();
});

test("what is not built yet says so", () => {
  render(<FrontPageScreen hasAccount />);

  // The note web, five features and export.
  expect(screen.getAllByText("Coming later")).toHaveLength(7);
});

test("choosing a note shows the sentence behind its links", () => {
  render(<FrontPageScreen hasAccount />);

  fireEvent.click(screen.getByRole("button", { name: /City of water/ }));

  expect(screen.getByText(/Page 41/)).toBeDefined();
});

test("an earlier stage shows fewer notes", () => {
  render(<FrontPageScreen hasAccount />);

  fireEvent.click(screen.getByRole("button", { name: "Day one" }));

  expect(note(/A walk by the canal/)?.className).toContain("shown");
  expect(note(/City of water/)?.className).not.toContain("shown");
});

test("in view, it plays the year once, and pausing stops it", () => {
  vi.useFakeTimers();
  render(<FrontPageScreen hasAccount />);

  act(scrollIntoView);
  expect(screen.getByText("Day one. A single page.")).toBeDefined();
  act(() => {
    vi.advanceTimersByTime(1800);
  });
  expect(screen.getByText(/A month in/)).toBeDefined();

  fireEvent.click(screen.getByRole("button", { name: "Pause motion" }));
  act(() => {
    vi.advanceTimersByTime(10_000);
  });

  expect(screen.getByText(/A month in/)).toBeDefined();
  expect(screen.getByRole("button", { name: "Play motion" })).toBeDefined();
});

test("when less motion is asked for, it stands still", () => {
  matching.add("(prefers-reduced-motion: reduce)");
  render(<FrontPageScreen hasAccount />);

  act(scrollIntoView);

  expect(screen.getByText(/A year in/)).toBeDefined();
  expect(screen.queryByRole("button", { name: "Pause motion" })).toBeNull();
});

test("a phone leaves out the notes it has no room for", () => {
  matching.add("(max-width: 640px)");
  render(<FrontPageScreen hasAccount />);

  expect(note(/City of water/)).not.toBeNull();
  expect(note(/The old survey map/)).toBeNull();
});
