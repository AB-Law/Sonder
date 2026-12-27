import { expect, test, type Locator, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** Leaves the text for the toolbar and tabs along to a control. */
async function tabTo(page: Page, control: Locator) {
  await page.keyboard.press("Escape");
  for (let step = 0; step < 20; step += 1) {
    if (await control.evaluate((element) => element === document.activeElement))
      break;
    await page.keyboard.press("Tab");
  }
  await expect(control).toBeFocused();
}

async function press(page: Page, name: string) {
  await tabTo(page, page.getByRole("button", { name, exact: true }));
  await page.keyboard.press("Enter");
  await expect(page.getByRole("textbox", { name: "Note text" })).toBeFocused();
}

/** A list keeps the focus, so Escape goes back to the text. */
async function pick(page: Page, name: string, option: string) {
  const list = page.getByRole("combobox", { name });
  await tabTo(page, list);
  await page.keyboard.type(option);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("textbox", { name: "Note text" })).toBeFocused();
}

/** One line in one style, then a new line. */
async function line(page: Page, words: string) {
  await page.keyboard.type(words);
  await page.keyboard.press("Enter");
}

const WORD_STYLES = [
  ["Bold", "strong"],
  ["Italic", "em"],
  ["Underline", "u"],
  ["Strikethrough", "s"],
  ["Highlight", "mark"],
] as const;

test("every style set by keyboard survives a reload", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await line(page, "Styles");

  for (const [name] of WORD_STYLES) {
    await press(page, name);
    await page.keyboard.type(`${name} words`);
    await press(page, name);
    await page.keyboard.press("Enter");
  }
  await pick(page, "Font", "Monospace");
  await line(page, "Typed mono");
  await pick(page, "Font", "Newsreader");
  await pick(page, "Text size", "Large");
  await line(page, "Typed large");
  await pick(page, "Text size", "Normal");
  await pick(page, "Paragraph style", "Subheading");
  await line(page, "A subheading");
  await press(page, "Centre");
  await line(page, "In the middle");
  await press(page, "Centre");
  await press(page, "Divider");
  await press(page, "Numbered list");
  await line(page, "First");
  await line(page, "");
  await press(page, "Bulleted list");
  await page.keyboard.type("Last");
  await expect(page.getByRole("status")).toHaveText("Saved");

  await page.reload();

  for (const [name, tag] of WORD_STYLES) {
    await expect(text.locator(tag)).toHaveText(`${name} words`);
  }
  await expect(text.locator("[data-font=mono]")).toHaveText("Typed mono");
  await expect(text.locator("[data-size=large]")).toHaveText("Typed large");
  await expect(text.locator("h3")).toHaveText("A subheading");
  await expect(text.getByText("In the middle")).toHaveCSS(
    "text-align",
    "center",
  );
  await expect(text.locator("hr")).toHaveCount(1);
  await expect(text.locator("ol li")).toHaveText("First");
  await expect(text.locator("ul li")).toHaveText("Last");
});
