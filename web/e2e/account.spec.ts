import { expect, test } from "@playwright/test";

const EMAIL = "sam@example.com";
const PASSWORD = "a short sentence works";

test("register, sign out and sign in again, by keyboard", async ({ page }) => {
  await page.goto("/");
  await page
    .getByRole("banner")
    .getByRole("link", { name: "Create account" })
    .press("Enter");

  await expect(
    page.getByRole("heading", { name: "Create your account" }),
  ).toBeVisible();
  await page.getByLabel("Name").fill("Sam");
  await page.getByLabel("Email").fill(EMAIL);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
  // HOME-4: a new account sees no empty sections.
  await expect(page.getByText("This fills as you write")).toBeVisible();
  await expect(page.getByText("Recent work", { exact: true })).toHaveCount(0);
  await expect(page.getByText("Unfinished ideas", { exact: true })).toHaveCount(
    0,
  );
  // HOME-7: none found, so no section.
  await expect(page.getByText("Connections", { exact: true })).toHaveCount(0);

  await page.getByRole("button", { name: "Sign out" }).press("Enter");
  await expect(
    page.getByRole("heading", { name: "Welcome back" }),
  ).toBeVisible();

  await page
    .getByRole("link", { name: "Forgot your password?" })
    .press("Enter");
  await expect(page.getByText("sonder.cli.reset_password")).toBeVisible();
  await page.getByRole("link", { name: "Back to sign in" }).press("Enter");

  await page.getByLabel("Email").fill(EMAIL);
  await page.getByLabel("Password", { exact: true }).fill("not the password");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("alert")).toContainText("do not match");

  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();

  // The sign-in is remembered when the page is opened again.
  await page.reload();
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();

  // Once the account exists, the front page offers only to sign in.
  await page.context().clearCookies();
  await page.goto("/");
  await expect(page.getByRole("link", { name: /Create/ })).toHaveCount(0);
  await page
    .getByRole("banner")
    .getByRole("link", { name: "Sign in" })
    .press("Enter");
  await expect(
    page.getByRole("heading", { name: "Welcome back" }),
  ).toBeVisible();
});
