import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { App } from "./App";
import { ACCOUNT, fakeApi } from "./test/fakeApi";

afterEach(cleanup);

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
  [true, "Create your account"],
  [false, "Welcome back"],
])("with registration open: %s, it shows %s", async (open, title) => {
  fakeApi({
    "/auth/me": SIGNED_OUT,
    "/auth/registration": { status: 200, body: { open } },
  });
  render(<App />);

  expect(await heading(title)).toBeDefined();
});

test("when nothing answers it says so, and can try again", async () => {
  const answers: Parameters<typeof fakeApi>[0] = { "/auth/me": "down" };
  fakeApi(answers);
  render(<App />);
  await screen.findByRole("alert");

  answers["/auth/me"] = { status: 200, body: ACCOUNT };
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByText(/Signed in as Sam/)).toBeDefined();
});

test("signing out leads to the sign-in screen", async () => {
  fakeApi({
    "/auth/me": { status: 200, body: ACCOUNT },
    "/auth/sign-out": { status: 204 },
  });
  render(<App />);

  fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));

  expect(await heading("Welcome back")).toBeDefined();
});

test("a failed sign-out says you are still signed in", async () => {
  fakeApi({
    "/auth/me": { status: 200, body: ACCOUNT },
    "/auth/sign-out": "down",
  });
  render(<App />);

  fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));

  expect((await screen.findByRole("alert")).textContent).toContain(
    "still signed in",
  );
});
