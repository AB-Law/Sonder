import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("Details opens beside a note, and the keyboard closes it", async ({
  page,
}) => {
  await signIn(page);
  await page.goto("/");
  await page.getByRole("button", { name: "New note" }).click();
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  const details = page.getByRole("complementary", { name: "Details" });
  await expect(details).toBeVisible();

  await page.keyboard.press("Control+Backslash");
  await expect(details).toBeHidden();
  await expect(text).toBeFocused();
  await page.keyboard.press("Control+Backslash");
  await expect(details).toBeVisible();
  await expect(text).toBeFocused();
});

test("on a phone Details takes the focus and gives it back", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await signIn(page);
  await page.goto("/");
  await page.getByRole("button", { name: "New note" }).click();
  await expect(page.getByRole("textbox", { name: "Note text" })).toBeFocused();
  const details = page.getByRole("complementary", { name: "Details" });
  await expect(details).toBeHidden();

  const button = page.getByRole("button", { name: "Details" });
  await button.press("Enter");
  await expect(details.getByRole("button", { name: "Close" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(details).toBeHidden();
  await expect(button).toBeFocused();
});
