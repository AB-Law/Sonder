import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { App } from "../../App";
import { computerTimeZone } from "../../session/preferencesApi";
import { ACCOUNT, fakeApi } from "../../test/fakeApi";

afterEach(() => {
  cleanup();
  window.history.replaceState(null, "", "/");
});

const SIGNED_IN = { status: 200, body: ACCOUNT };
const SAVED = { theme: "dark", time_zone: "Asia/Kolkata" };

function open(answers: Parameters<typeof fakeApi>[0]) {
  window.history.replaceState(null, "", "/#preferences");
  const sent = fakeApi(answers);
  render(<App />);
  return sent;
}

function zone() {
  return screen.findByLabelText("Time zone");
}

test("it says it is loading", async () => {
  open({ "/auth/me": SIGNED_IN, "/preferences": "never" });

  expect(await screen.findByText("Loading your preferences…")).toBeDefined();
});

test("a failed load can be tried again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {
    "/auth/me": SIGNED_IN,
    "/preferences": "down",
  };
  open(answers);
  await screen.findByRole("alert");

  answers["/preferences"] = { status: 200, body: SAVED };
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await zone()).toHaveProperty("value", "Asia/Kolkata");
  expect(screen.getByLabelText("Dark")).toHaveProperty("checked", true);
  // The theme is applied by an effect, which can run after the form appears.
  await vi.waitFor(() => {
    expect(document.documentElement.dataset.theme).toBe("dark");
  });
});

test("with no time zone yet, it saves the computer's", async () => {
  const empty = { theme: "system", time_zone: null };
  const sent = open({
    "/auth/me": SIGNED_IN,
    "/preferences": { status: 200, body: empty },
  });

  expect(await zone()).toHaveProperty("value", computerTimeZone());
  expect(sent.map((request) => request.body)).toContain(
    JSON.stringify({ theme: "system", time_zone: computerTimeZone() }),
  );
  expect(document.documentElement.dataset.theme).toBeUndefined();
});

test("saving sends the choice and applies the theme", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {
    "/auth/me": SIGNED_IN,
    "/preferences": { status: 200, body: SAVED },
  };
  const sent = open(answers);
  await zone();

  const chosen = { theme: "light", time_zone: "UTC" };
  answers["/preferences"] = { status: 200, body: chosen };
  fireEvent.click(screen.getByLabelText("Light"));
  fireEvent.change(await zone(), { target: { value: "UTC" } });
  fireEvent.click(screen.getByRole("button", { name: "Save" }));

  await vi.waitFor(() => {
    expect(screen.getByRole("status").textContent).toBe("Saved.");
  });
  expect(sent.at(-1)?.body).toBe(JSON.stringify(chosen));
  expect(document.documentElement.dataset.theme).toBe("light");
});

test("a failed save says so and keeps the old theme", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {
    "/auth/me": SIGNED_IN,
    "/preferences": { status: 200, body: SAVED },
  };
  open(answers);
  await zone();

  answers["/preferences"] = "down";
  fireEvent.click(screen.getByLabelText("Light"));
  fireEvent.click(screen.getByRole("button", { name: "Save" }));

  expect((await screen.findByRole("alert")).textContent).toContain("Not saved");
  expect(document.documentElement.dataset.theme).toBe("dark");
});

test("signing out goes back to the computer's theme", async () => {
  fakeApi({
    "/auth/me": SIGNED_IN,
    "/preferences": { status: 200, body: SAVED },
    "/auth/sign-out": { status: 204 },
  });
  render(<App />);
  await vi.waitFor(() => {
    expect(document.documentElement.dataset.theme).toBe("dark");
  });

  window.location.hash = "#preferences";
  fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));

  await screen.findByRole("heading", { name: "Welcome back" });
  expect(document.documentElement.dataset.theme).toBeUndefined();
});
