import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

// No key is saved here, so no company is ever called.
test("AI settings open from Settings and take a key by keyboard", async ({
  page,
}) => {
  await signIn(page);
  await page.getByRole("link", { name: "Settings" }).press("Enter");
  await page
    .getByRole("navigation", { name: "Settings" })
    .getByRole("link", { name: "AI" })
    .press("Enter");

  await expect(
    page.getByRole("heading", { name: "AI", level: 1 }),
  ).toBeVisible();
  await expect(page.getByText(/No cloud AI is set up/)).toBeVisible();
  const add = page.getByRole("button", { name: "Add Anthropic key" });
  await add.press("Enter");
  await expect(page.getByLabel("Paste the key")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(add).toBeFocused();
});
