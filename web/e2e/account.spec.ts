import { expect, test } from "@playwright/test";

const EMAIL = "sam@example.com";
const PASSWORD = "a short sentence works";

test("register, sign out and sign in again, by keyboard", async ({ page }) => {
  await page.goto("/");

  await expect(
    page.getByRole("heading", { name: "Create your account" }),
  ).toBeVisible();
  await page.getByLabel("Name").fill("Sam");
  await page.getByLabel("Email").fill(EMAIL);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.keyboard.press("Enter");
  await expect(page.getByText("Signed in as Sam")).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).press("Enter");
  await expect(
    page.getByRole("heading", { name: "Welcome back" }),
  ).toBeVisible();

  await page.getByLabel("Email").fill(EMAIL);
  await page.getByLabel("Password", { exact: true }).fill("not the password");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("alert")).toContainText("do not match");

  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.keyboard.press("Enter");
  await expect(page.getByText("Signed in as Sam")).toBeVisible();

  // The sign-in is remembered when the page is opened again.
  await page.reload();
  await expect(page.getByText("Signed in as Sam")).toBeVisible();
});
