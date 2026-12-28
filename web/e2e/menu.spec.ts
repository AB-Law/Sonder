import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("the menu moves between screens and hides, by keyboard", async ({
  page,
}) => {
  await signIn(page);
  const menu = page.getByRole("navigation", { name: "Main" });
  const today = menu.getByRole("link", { name: "Today" });
  await today.press("Enter");
  await expect(page).toHaveURL(/\/today$/);
  await expect(today).toHaveAttribute("aria-current", "page");

  // Settings and the start screen, from an address that is not the start.
  await menu.getByRole("link", { name: "Settings" }).press("Enter");
  await expect(
    page.getByRole("heading", { name: "Preferences" }),
  ).toBeVisible();

  const toggle = page.getByRole("button", { name: "Menu" });
  await toggle.press("Enter");
  await expect(menu).toBeHidden();
  await page.reload();
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await toggle.press("Enter");
  await menu.getByRole("link", { name: "Library" }).press("Enter");
  await expect(page).toHaveURL(/#library$/);
});

test("a phone has the menu as a bar at the bottom", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 780 });
  await signIn(page);
  const bar = page.getByRole("navigation", { name: "Main" });

  await bar.getByRole("link", { name: "Today" }).click();
  await expect(page).toHaveURL(/\/today$/);
  await bar.getByRole("button", { name: "More" }).click();
  await bar.getByRole("link", { name: "Settings" }).click();
  await expect(
    page.getByRole("heading", { name: "Preferences" }),
  ).toBeVisible();

  await bar.getByRole("button", { name: "Capture" }).click();
  await expect(
    page.getByRole("textbox", { name: "Your thought" }),
  ).toBeFocused();
});
