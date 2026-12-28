import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("a note is deleted for good after a question, and links say so", async ({
  page,
}) => {
  await signIn(page);
  const text = page.getByRole("textbox", { name: "Note text" });
  const saved = page.getByRole("status");
  const name = `Burnt letter ${String(Date.now())}`;

  await page.getByRole("button", { name: "New note" }).press("Enter");
  await expect(text).toBeFocused();
  await page.keyboard.type(name);
  await expect(saved).toHaveText("Saved");
  const target = new URL(page.url()).pathname;

  await page.getByRole("button", { name: "← Home" }).click();
  await page.getByRole("button", { name: "New note" }).press("Enter");
  await expect(text).toBeFocused();
  await page.keyboard.type(`Attic. See @${name.slice(6)}`);
  await expect(page.getByRole("option", { name })).toBeVisible();
  await page.keyboard.press("Enter");
  await expect(saved).toHaveText("Saved");
  const source = page.url();

  await page.goto(target);
  const remove = page.getByRole("button", { name: "Delete note" });
  await remove.click();
  await page.getByRole("button", { name: "Cancel" }).click();
  await expect(text).toContainText(name);
  await remove.click();
  await page.getByRole("button", { name: "Delete for good" }).press("Enter");
  await expect(page).toHaveURL(/\/$/);

  await page.goto(target);
  await expect(page.getByText("There is no such note")).toBeVisible();
  await page.goto(source);
  await expect(text).toContainText(`${name} (deleted)`);
});
