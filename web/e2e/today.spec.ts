import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("a past day keeps its text after leaving and coming back", async ({
  page,
}) => {
  await signIn(page);
  // Other tests write today's page in this zone, and some leave another saved.
  await page.request.put("/api/preferences", {
    data: { theme: "system", time_zone: "UTC" },
  });
  await page.goto("/");
  await page.getByRole("link", { name: "Today" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Page text" });
  await expect(text).toBeVisible();

  await page.getByRole("button", { name: "Previous day" }).press("Enter");
  await expect(page).toHaveURL(/\/today\/\d{4}-\d{2}-\d{2}$/);
  await expect(page.getByRole("button", { name: "Go to today" })).toBeVisible();
  await text.click();
  await page.keyboard.type("Walked the canal.");
  // Leave before the pause that saves, so leaving has to save it.
  await page.getByRole("button", { name: "Go to today" }).click();
  await expect(text).not.toContainText("Walked the canal.");

  await page.getByRole("button", { name: "Previous day" }).click();
  await expect(text).toHaveText("Walked the canal.");
  await page.reload();
  await expect(text).toHaveText("Walked the canal.");
  await page.getByRole("button", { name: "Month", exact: true }).click();
  await expect(
    page.getByRole("button", { name: /has writing/ }).first(),
  ).toBeVisible();
});
