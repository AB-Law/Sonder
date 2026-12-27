import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { ACCOUNT, fakeApi } from "../../test/fakeApi";
import { ForgottenPasswordScreen } from "./ForgottenPasswordScreen";
import { SignInScreen } from "./SignInScreen";

afterEach(cleanup);

function show() {
  const onSignedIn = vi.fn();
  render(<SignInScreen onSignedIn={onSignedIn} />);
  return onSignedIn;
}

function send() {
  fireEvent.change(screen.getByLabelText("Email"), {
    target: { value: ACCOUNT.email },
  });
  fireEvent.change(screen.getByLabelText("Password"), {
    target: { value: "a short sentence works" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
}

test("it starts empty, with no Google button yet", () => {
  show();

  expect(screen.getByLabelText("Email")).toHaveProperty("value", "");
  expect(screen.queryByRole("alert")).toBeNull();
  expect(screen.queryByText(/Google/)).toBeNull();
});

test("a forgotten password has a link to its help", () => {
  show();

  const link = screen.getByRole("link", { name: "Forgot your password?" });
  expect(link.getAttribute("href")).toBe("#forgotten-password");
});

test("the help gives the command and a way back", () => {
  render(<ForgottenPasswordScreen />);

  expect(screen.getByText(/sonder\.cli\.reset_password/)).toBeDefined();
  const back = screen.getByRole("link", { name: "Back to sign in" });
  expect(back.getAttribute("href")).toBe("#sign-in");
});

test("while signing in, the button says so", () => {
  fakeApi({ "/auth/sign-in": "never" });
  show();
  send();

  const button = screen.getByRole("button", { name: "Signing in…" });
  expect(button.getAttribute("aria-disabled")).toBe("true");
});

test("a good sign-in is passed on", async () => {
  fakeApi({ "/auth/sign-in": { status: 200, body: ACCOUNT } });
  const onSignedIn = show();
  send();

  await vi.waitFor(() => {
    expect(onSignedIn).toHaveBeenCalledWith(ACCOUNT);
  });
});

test.each([
  [{ status: 401 }, /do not match/],
  [{ status: 422 }, /do not match/],
  ["down", /not answering/],
] as const)("a reply of %j is explained", async (answer, message) => {
  fakeApi({ "/auth/sign-in": answer });
  show();
  send();

  expect((await screen.findByRole("alert")).textContent).toMatch(message);
});
