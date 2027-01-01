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

  await page.getByRole("link", { name: "Library" }).click();
  const listed = page.getByRole("listitem").filter({ hasText: "#inbox-test" });
  await expect(listed).toContainText("Culvert sounds");
  await expect(listed).toContainText("water under a road");
});

test("a thought is opened and deleted from the Inbox", async ({ page }) => {
  await signIn(page);
  await page.goto("/#inbox");
  await expect(page.getByRole("heading", { name: "Inbox" })).toBeVisible();
  await page.keyboard.press("c");
  await page.keyboard.type("A thought with a tpyo");
  await page.keyboard.press("Control+Enter");
  const row = page.getByRole("listitem").filter({ hasText: "with a tpyo" });

  await row.getByRole("link", { name: "Open" }).click();
  await expect(page.getByRole("textbox", { name: "Note text" })).toContainText(
    "with a tpyo",
  );
  await page.goBack();

  await row.getByRole("button", { name: "Delete" }).click();
  await page.getByRole("button", { name: "Delete for good" }).click();
  await expect(row).toBeHidden();
});
