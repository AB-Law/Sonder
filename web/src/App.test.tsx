import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { App } from "./App";
import { ACCOUNT, fakeApi } from "./test/fakeApi";

afterEach(() => {
  cleanup();
  window.history.replaceState(null, "", "/");
});

const SIGNED_OUT = { status: 401 };

function heading(name: string) {
  return screen.findByRole("heading", { level: 1, name });
}

test("it says it is opening until the app answers", () => {
  fakeApi({ "/auth/me": "never" });
  render(<App />);

  expect(screen.getByRole("status").textContent).toBe("Opening…");
});

test.each([
  [true, "Create account", "Create your account"],
  [false, "Sign in", "Welcome back"],
])(
  "with registration open: %s, the front page leads by %s to %s",
  async (open, link, title) => {
    fakeApi({
      "/auth/me": SIGNED_OUT,
      "/auth/registration": { status: 200, body: { open } },
    });
    render(<App />);
    await heading("No thoughtstands alone.");

    fireEvent.click(
      within(screen.getByRole("banner")).getByRole("link", { name: link }),
    );

    expect(await heading(title)).toBeDefined();
  },
);

test("when nothing answers it says so, and can try again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = { "/auth/me": "down" };
  fakeApi(answers);
  render(<App />);
  await screen.findByRole("alert");

  answers["/auth/me"] = { status: 200, body: ACCOUNT };
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await heading("Home")).toBeDefined();
});

test("signing out leads to the sign-in screen", async () => {
  fakeApi({
    "/auth/me": { status: 200, body: ACCOUNT },
    "/auth/sign-out": { status: 204 },
  });
  window.history.replaceState(null, "", "#preferences");
  render(<App />);

  fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));

  expect(await heading("Welcome back")).toBeDefined();
});

test("a failed sign-out says you are still signed in", async () => {
  fakeApi({
    "/auth/me": { status: 200, body: ACCOUNT },
    "/auth/sign-out": "down",
  });
  window.history.replaceState(null, "", "#preferences");
  render(<App />);

  fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));

  expect(await screen.findByText(/still signed in/)).toBeDefined();
});

test("on a hosted server with accounts, sign-in leads to an invitation", async () => {
  window.history.replaceState(null, "", "#sign-in");
  fakeApi({
    "/auth/me": SIGNED_OUT,
    "/auth/registration": {
      status: 200,
      body: { open: false, invitation_needed: true },
    },
  });
  render(<App />);

  fireEvent.click(
    await screen.findByRole("link", { name: "I have an invitation" }),
  );

  expect(await heading("Create your account")).toBeDefined();
  expect(screen.getByLabelText("Invitation code")).toBeDefined();
});
