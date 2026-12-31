import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { ACCOUNT, fakeApi } from "../../test/fakeApi";
import { RegisterScreen } from "./RegisterScreen";

afterEach(cleanup);

const PASSWORD = "a short sentence works";

function show() {
  const onSignedIn = vi.fn();
  const onSignIn = vi.fn();
  render(<RegisterScreen onSignedIn={onSignedIn} onSignIn={onSignIn} />);
  return { onSignedIn, onSignIn };
}

function type(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

function send(password = PASSWORD) {
  type("Name", ACCOUNT.name);
  type("Email", ACCOUNT.email);
  type("Password", password);
  fireEvent.click(screen.getByRole("button", { name: "Create account" }));
}

test("it starts empty, with no errors", () => {
  show();

  expect(screen.getByLabelText("Name")).toHaveProperty("value", "");
  expect(screen.queryByRole("alert")).toBeNull();
  expect(screen.getByText(/At least 15 characters/)).toBeDefined();
});

test("wrong boxes say why, get focus and nothing is sent", () => {
  const sent = fakeApi({});
  show();

  fireEvent.click(screen.getByRole("button", { name: "Create account" }));

  expect(screen.getByText("Enter a name, or a nickname.")).toBeDefined();
  expect(screen.getByText(/Enter an email address/)).toBeDefined();
  expect(screen.getByText(/This has 0/)).toBeDefined();
  expect(document.activeElement).toBe(screen.getByLabelText("Name"));
  expect(sent).toEqual([]);
});

test("while creating, a second press sends nothing more", async () => {
  const sent = fakeApi({ "/auth/register": "never" });
  show();
  send();

  const button = screen.getByRole("button", { name: /Creating/ });
  fireEvent.click(button);

  expect(button.getAttribute("aria-disabled")).toBe("true");
  await vi.waitFor(() => {
    expect(sent).toHaveLength(1);
  });
});

test("a created account is passed on", async () => {
  const sent = fakeApi({ "/auth/register": { status: 201, body: ACCOUNT } });
  const { onSignedIn } = show();
  send();

  await vi.waitFor(() => {
    expect(onSignedIn).toHaveBeenCalledWith(ACCOUNT);
  });
  expect(sent[0]?.body).toContain(PASSWORD);
});

test.each([
  ["down", /not answering/],
  [{ status: 500 }, /not answering/],
  [{ status: 422 }, /Check each box/],
] as const)("a reply of %j is explained", async (answer, message) => {
  fakeApi({ "/auth/register": answer });
  show();
  send();

  expect((await screen.findByRole("alert")).textContent).toMatch(message);
});

test("a copy that already has an account points to sign in", async () => {
  fakeApi({ "/auth/register": { status: 409 } });
  const { onSignIn } = show();
  send();

  fireEvent.click(await screen.findByRole("button", { name: "Sign in" }));

  expect(onSignIn).toHaveBeenCalled();
});

test("the password can be shown and hidden", () => {
  show();

  fireEvent.click(screen.getByRole("button", { name: "Show password" }));
  expect(screen.getByLabelText("Password")).toHaveProperty("type", "text");

  fireEvent.click(screen.getByRole("button", { name: "Hide password" }));
  expect(screen.getByLabelText("Password")).toHaveProperty("type", "password");
});

test("a hosted server takes the code from an invitation link", async () => {
  window.history.replaceState(null, "", "#invitation=a-code");
  const sent = fakeApi({ "/auth/register": { status: 403 } });
  render(
    <RegisterScreen invitationNeeded onSignedIn={vi.fn()} onSignIn={vi.fn()} />,
  );

  expect(screen.getByText(/can read what you store/)).toBeDefined();
  expect(screen.getByLabelText("Invitation code")).toHaveProperty(
    "value",
    "a-code",
  );
  send();

  expect((await screen.findByRole("alert")).textContent).toMatch(
    /cannot be used/,
  );
  expect(sent[0]?.body).toContain('"invitation":"a-code"');
  window.history.replaceState(null, "", "/");
});

test("a hosted server links to the privacy page in a new tab", () => {
  render(
    <RegisterScreen invitationNeeded onSignedIn={vi.fn()} onSignIn={vi.fn()} />,
  );

  const link = screen.getByRole("link", { name: /Privacy/ });

  expect(link.getAttribute("href")).toBe("#privacy");
  expect(link.getAttribute("target")).toBe("_blank");
});

test("your own copy has no privacy link", () => {
  show();

  expect(screen.queryByRole("link", { name: /Privacy/ })).toBeNull();
});
