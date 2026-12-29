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

// Nothing listens on port 1, so no model is ever called.
test("your own model is chosen and kept", async ({ page }) => {
  await signIn(page);
  await page.goto("/#preferences/ai");
  const own = page.getByRole("region", { name: "Your own model" });
  await own.getByLabel("Server address").fill("http://127.0.0.1:1");
  await own.getByLabel("Model name").fill("qwen/qwen3.5-9b");
  await own.getByLabel("Thinking").selectOption("low");
  await own.getByRole("checkbox").check();
  await own.getByRole("button", { name: "Save" }).press("Enter");

  await expect(page.getByText("Your model is saved.")).toBeVisible();
  await page.reload();
  await expect(own.getByLabel("Model name")).toHaveValue("qwen/qwen3.5-9b");
  await expect(own.getByText("Not running")).toBeVisible();
});
