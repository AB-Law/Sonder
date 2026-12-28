import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("Write, Split and Map lose nothing, by keyboard", async ({ page }) => {
  await signIn(page);
  await page.goto("/");
  await page.getByRole("button", { name: "New note" }).click();
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type("Buried rivers");
  await page.keyboard.press("ArrowLeft");
  await page.keyboard.press("ArrowLeft");

  const map = page.getByRole("region", { name: "Map of this note" });
  await page.getByRole("button", { name: "Split" }).press("Enter");
  await expect(text).toBeVisible();
  await expect(
    map.getByRole("button", { name: "Buried rivers" }),
  ).toBeVisible();

  await page.getByRole("button", { name: "Map" }).press("Enter");
  await expect(text).toBeHidden();
  await page.getByRole("button", { name: "Write" }).press("Enter");
  await expect(map).toHaveCount(0);

  // Focusing the text again puts the cursor back where it was.
  await text.focus();
  await page.keyboard.type("!");
  await expect(text).toHaveText("Buried rive!rs");

  await page.getByRole("button", { name: "Map" }).press("Enter");
  await page.reload();
  await expect(
    map.getByRole("button", { name: "Buried rive!rs" }),
  ).toBeVisible();
});
