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
  const where = page.getByRole("group", { name: "Where should AI run?" });
  await expect(
    where.getByRole("radio", { name: "On my computer" }),
  ).toBeChecked();
  await where.getByRole("radio", { name: "In the cloud" }).press("Space");
  await expect(page.getByText(/No key yet/)).toBeVisible();
  const add = page.getByRole("button", { name: "Add Anthropic key" });
  await add.press("Enter");
  await expect(page.getByLabel("Paste the key")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(add).toBeFocused();
  // The other tests in this file expect the default.
  await where.getByText("On my computer").click();
  await expect(page.getByLabel("Server address")).toBeVisible();
});

// Nothing listens on port 1, so no model is ever called.
test("your own model is chosen and kept", async ({ page }) => {
  await signIn(page);
  await page.goto("/#preferences/ai");
  const own = page.getByRole("region", { name: "Model on this computer" });
  await own.getByLabel("Server address").fill("http://127.0.0.1:1");
  await own.getByLabel("Model name").fill("qwen/qwen3.5-9b");
  await own.getByText("Advanced").click();
  await own.getByLabel("Thinking").selectOption("low");
  await own.getByRole("checkbox").check();
  await own.getByRole("button", { name: "Save" }).press("Enter");

  await expect(page.getByText("Your model is saved.")).toBeVisible();
  await page.reload();
  await expect(own.getByLabel("Model name")).toHaveValue("qwen/qwen3.5-9b");
  await expect(own.getByText("Not running")).toBeVisible();
});

test("finding your views is switched off and on by keyboard", async ({
  page,
}) => {
  await signIn(page);
  await page.goto("/#preferences/ai");
  const views = page.getByRole("region", { name: "Finding your views" });
  const find = views.getByRole("switch", { name: "Find my views" });
  await expect(find).toBeChecked();
  await expect(views.getByText("$0.00")).toBeVisible();

  await find.press("Space");
  await expect(page.getByText("Finding your views is off.")).toBeVisible();
  await page.reload();
  await expect(find).not.toBeChecked();

  await find.press("Space");
  await expect(page.getByText("Finding your views is on.")).toBeVisible();
  await expect(find).toBeFocused();
});
