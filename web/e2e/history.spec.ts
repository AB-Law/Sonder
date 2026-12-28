import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** Types, and waits until it is stored. */
async function write(page: Page, words: string) {
  await page.keyboard.type(words);
  await expect(page.getByText("Saved", { exact: true })).toBeVisible();
}

test("an earlier version is restored by keyboard, and nothing is lost", async ({
  page,
}) => {
  await signIn(page);
  await page.goto("/");
  await page.getByRole("button", { name: "New note" }).click();
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await write(page, "Buried rivers");
  await page.keyboard.press("Enter");
  await write(page, "Cities hide their water.");
  await page.getByRole("button", { name: "History" }).press("Enter");

  await page.getByRole("button", { name: /earlier save/ }).press("Enter");
  await page.getByRole("button", { name: /First version/ }).press("Enter");
  await page
    .getByRole("button", { name: "Restore this version" })
    .press("Enter");
  await expect(page.getByText("Nothing was lost.")).toBeVisible();
  await expect(
    page.getByRole("button", { name: /Before restoring/ }),
  ).toBeVisible();

  await page.getByRole("button", { name: "← Back to the note" }).press("Enter");
  await expect(text).toBeVisible();
  await expect(text).not.toContainText("Cities hide their water.");
});
