import { expect, test } from "@playwright/test";

test("HOST-15: the privacy page opens without signing in", async ({ page }) => {
  await page.goto("/#privacy");

  await expect(
    page.getByRole("heading", { level: 1, name: "Privacy on this Sonder" }),
  ).toBeVisible();
  await expect(
    page.getByText("Whoever runs this server can read what you store here"),
  ).toBeVisible();
});
