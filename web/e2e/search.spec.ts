import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("a shortcut finds a note and opens it at the paragraph", async ({
  page,
}) => {
  await signIn(page);
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type("Lost harbours");
  await page.keyboard.press("Enter");
  for (let line = 1; line <= 30; line += 1) {
    await page.keyboard.type(`Line ${String(line)}`);
    await page.keyboard.press("Enter");
  }
  await page.keyboard.type("The quayside smelled of tar.");
  await expect(page.getByRole("status")).toHaveText("Saved");

  await page.keyboard.press("ControlOrMeta+k");
  const box = page.getByRole("searchbox", { name: "Words to find" });
  await expect(box).toBeFocused();
  await page.keyboard.type("quayside");
  await expect(page.getByRole("status")).toHaveText("1 result");
  await expect(page.locator("mark")).toHaveText("quayside");

  await page.getByRole("link", { name: "Lost harbours" }).press("Enter");
  const found = page.locator(".note-found");
  await expect(found).toHaveText("The quayside smelled of tar.");
  await expect(found).toBeInViewport();
  await expect(text).toBeFocused();

  await page.goBack();
  await expect(box).toHaveValue("quayside");
  await expect(page.getByRole("link", { name: "Lost harbours" })).toBeVisible();
});
