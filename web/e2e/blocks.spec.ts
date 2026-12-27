import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

async function newNote(page: Page, title: string) {
  await signIn(page);
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type(title);
  await page.keyboard.press("Enter");
  return text;
}

/** Leaves the text for the toolbar, tabs to a button and presses it. */
async function press(page: Page, name: string) {
  const button = page.getByRole("button", { name, exact: true });
  await page.keyboard.press("Escape");
  for (let step = 0; step < 30; step += 1) {
    if (await button.evaluate((element) => element === document.activeElement))
      break;
    await page.keyboard.press("Tab");
  }
  await expect(button).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("textbox", { name: "Note text" })).toBeFocused();
}

test("ticks set by keyboard survive a reload", async ({ page }) => {
  const text = await newNote(page, "Jobs");
  await press(page, "Check list");
  await page.keyboard.type("Walk the canal");
  await page.keyboard.press("Control+Enter");
  await page.keyboard.press("Enter");
  await page.keyboard.type("Find the survey");
  await expect(page.getByRole("status")).toHaveText("Saved");

  await page.reload();

  const ticks = text.getByRole("checkbox");
  await expect(ticks).toHaveCount(2);
  await expect(ticks.first()).toBeChecked();
  await expect(ticks.last()).not.toBeChecked();
  // By pointer too.
  await ticks.last().click();
  await expect(page.getByRole("status")).toHaveText("Saved");
  await page.reload();
  await expect(ticks.last()).toBeChecked();
});

test("a table is filled by keyboard and survives a reload", async ({
  page,
}) => {
  const text = await newNote(page, "Rivers");
  await press(page, "Table");
  // Tab goes to the next cell, and adds a row after the last one.
  for (const words of ["River", "Covered in", "Fleet", "1769", "Effra"]) {
    await page.keyboard.type(words);
    await page.keyboard.press("Tab");
  }
  await page.keyboard.type("1880");
  await press(page, "Add column");
  await expect(page.getByRole("status")).toHaveText("Saved");

  await page.reload();

  await expect(text.locator("th")).toHaveText(["River", "Covered in", ""]);
  await expect(text.locator("td")).toHaveText([
    "Fleet",
    "1769",
    "",
    "Effra",
    "1880",
    "",
  ]);
});
