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

test("the bar above a note fits a phone", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await signIn(page);
  await page.goto("/");
  await page.getByRole("button", { name: "New note" }).click();
  await expect(page.getByRole("textbox", { name: "Note text" })).toBeFocused();
  await page.keyboard.type("Fits on a phone");
  await expect(page.getByRole("status")).toHaveText("Saved");
  // History and Details are the last in the bar, and only once it is saved.
  await expect(page.getByRole("button", { name: "History" })).toBeInViewport({
    ratio: 1,
  });
  await expect(page.getByRole("button", { name: "Details" })).toBeInViewport({
    ratio: 1,
  });
});
