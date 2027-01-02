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
  await page.getByRole("button", { name: "Move to bin" }).press("Enter");
  await expect(page).toHaveURL(/\/$/);

  await page.goto(target);
  await expect(page.getByText("There is no such note")).toBeVisible();
  await page.goto(source);
  await expect(text).toContainText(`${name} (deleted)`);

  await page.goto("/#library/bin");
  await page.getByRole("button", { name: `Restore ${name}` }).press("Enter");
  await page.getByRole("link", { name: "Open it" }).press("Enter");
  await expect(page).toHaveURL(target);
  await expect(text).toContainText(name);
});

test("a journal page is deleted by keyboard, and its day starts again", async ({
  page,
}) => {
  await signIn(page);
  const text = page.getByRole("textbox", { name: "Page text" });
  // A day long past, which no other test writes on.
  const day = "/today/2020-03-01";

  await page.goto(day);
  await text.click();
  await page.keyboard.type("Burnt the letter.");
  await expect(page.getByRole("status")).toHaveText("Saved");

  await page.getByRole("button", { name: "Details" }).press("Enter");
  await page.getByRole("button", { name: "Delete page" }).press("Enter");
  await expect(
    page.getByRole("heading", {
      name: "Delete the journal page of Sunday, 1 March 2020?",
    }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Move to bin" }).press("Enter");
  await expect(page).toHaveURL(/\/$/);

  await page.goto(day);
  await expect(text).toHaveText("");
});
