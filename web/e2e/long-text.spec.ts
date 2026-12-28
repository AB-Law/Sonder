import { expect, test, type Locator } from "@playwright/test";

import { signIn } from "./signIn";

/** 50,000 words, as a story with many short paragraphs. */
const STORY = Array.from(
  { length: 2500 },
  (_, i) => `Line ${String(i)} ${"of the story ".repeat(6)}ends.`,
);
const LANGUAGES = "हिन्दी क्षत्रिय, தமிழ் ஸ்ரீ, 👩🏽‍💻 🇮🇳 𠜎";

async function paste(box: Locator, text: string) {
  await box.evaluate((element, words) => {
    const data = new DataTransfer();
    data.setData("text/plain", words);
    const event = { clipboardData: data, bubbles: true, cancelable: true };
    element.dispatchEvent(new ClipboardEvent("paste", event));
  }, text);
}

const ends = (box: Locator) =>
  box.evaluate((element) => element.textContent.split("ends.").length - 1);

test("a long story in many languages is pasted whole", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: "New note" }).click();
  const box = page.getByRole("textbox", { name: "Note text" });
  const status = page.getByRole("status");
  await expect(box).toBeFocused();
  await page.keyboard.type("A long story");
  await page.keyboard.press("Enter");

  // The null and the half character are what a bad copy can bring along.
  await paste(box, [...STORY, `${LANGUAGES} a\0b\ud800c`].join("\n"));
  await expect(status).toHaveText("Saved", { timeout: 30_000 });
  await page.keyboard.type(" Typed after.");
  await expect(status).toHaveText("Saved", { timeout: 30_000 });

  await page.reload();
  await expect(box).toContainText(`${LANGUAGES} abc Typed after.`);
  expect(await ends(box)).toBe(STORY.length);
});
