import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("a captured thought is sorted into the Library by keyboard", async ({
  page,
}) => {
  await signIn(page);
  await page.getByRole("link", { name: "Inbox" }).press("Enter");
  await expect(page.getByRole("heading", { name: "Inbox" })).toBeVisible();

  await page.keyboard.press("c");
  await page.keyboard.type("Is there a word for water under a road?");
  await page.keyboard.press("Control+Enter");
  const row = page
    .getByRole("listitem")
    .filter({ hasText: "water under a road" });
  await expect(row).toBeVisible();

  await row.getByRole("button", { name: "Sort" }).press("e");
  await page.getByLabel("Title (optional)").fill("Culvert sounds");
  await page.getByLabel("Labels").fill("#inbox-test");
  await page.getByLabel("Labels").press("Enter");
  await expect(row).toBeHidden();

  await page.getByRole("button", { name: "Back to Sonder" }).click();
  await page.getByRole("link", { name: "Library" }).click();
  const listed = page.getByRole("listitem").filter({ hasText: "#inbox-test" });
  await expect(listed).toContainText("Culvert sounds");
  await expect(listed).toContainText("water under a road");
});
