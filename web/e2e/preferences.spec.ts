import { expect, test, type Page } from "@playwright/test";

// The account that account.spec.ts registers, or a new one if this runs first.
const ACCOUNT = {
  name: "Sam",
  email: "sam@example.com",
  password: "a short sentence works",
};

async function signIn(page: Page) {
  await page.request.post("/api/auth/register", { data: ACCOUNT });
  await page.request.post("/api/auth/sign-in", { data: ACCOUNT });
  await page.goto("/");
}

test("the theme and time zone survive signing out", async ({ page }) => {
  await signIn(page);
  await page.getByRole("link", { name: "Preferences" }).press("Enter");

  await page.getByLabel("Match this computer").press("ArrowDown");
  await page.getByLabel("Light").press("ArrowDown");
  await page.getByLabel("Time zone").selectOption("Asia/Tokyo");
  await page.getByRole("button", { name: "Save" }).press("Enter");
  await expect(page.getByRole("status")).toHaveText("Saved.");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");

  await page.getByRole("link", { name: "Back to Sonder" }).press("Enter");
  await page.getByRole("button", { name: "Sign out" }).press("Enter");
  await expect(page.locator("html")).not.toHaveAttribute("data-theme");

  await signIn(page);
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("link", { name: "Preferences" }).click();
  await expect(page.getByLabel("Time zone")).toHaveValue("Asia/Tokyo");
});
