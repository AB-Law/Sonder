import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

// A one-pixel PNG.
const PNG =
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==";

const picture = {
  name: "weir.png",
  mimeType: "image/png",
  buffer: Buffer.from(PNG, "base64"),
};

async function newNote(page: Page) {
  await signIn(page);
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  return text;
}

/** Whether the browser loaded the picture itself, not only the tag. */
async function loaded(page: Page, name: string) {
  const image = page.getByRole("img", { name });
  await expect(image).toBeVisible();
  await expect
    .poll(() =>
      image.evaluate((element) =>
        element instanceof HTMLImageElement ? element.naturalWidth : 0,
      ),
    )
    .toBeGreaterThan(0);
}

test("a picture and its description survive a reload", async ({ page }) => {
  const text = await newNote(page);
  await page.keyboard.type("Rivers");
  await page.keyboard.press("Enter");
  await page.getByLabel("Picture to add").setInputFiles(picture);
  await page.getByLabel("Picture description").fill("The weir");
  await expect(page.getByRole("status")).toHaveText("Saved");

  await page.reload();

  await expect(text.locator("h1")).toHaveText("Rivers");
  await loaded(page, "The weir");
});

test("a picture dropped into an empty note is kept", async ({ page }) => {
  const text = await newNote(page);
  const data = await page.evaluateHandle((base64) => {
    const bytes = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
    const transfer = new DataTransfer();
    transfer.items.add(new File([bytes], "weir.png", { type: "image/png" }));
    return transfer;
  }, PNG);
  const box = await text.locator("p").boundingBox();
  await text.dispatchEvent("drop", {
    dataTransfer: data,
    clientX: (box?.x ?? 0) + 5,
    clientY: (box?.y ?? 0) + 5,
  });
  await expect(page.getByRole("img")).toHaveCount(1);
  await expect(page.getByRole("status")).toHaveText("Saved");

  await page.reload();

  await loaded(page, "Picture without a description");
});

test("a pasted picture goes into the note", async ({ page }) => {
  const text = await newNote(page);
  await page.keyboard.type("Pasted");
  await page.keyboard.press("Enter");
  await text.evaluate((element, base64) => {
    const bytes = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
    const clipboardData = new DataTransfer();
    clipboardData.items.add(
      new File([bytes], "weir.png", { type: "image/png" }),
    );
    element.dispatchEvent(
      new ClipboardEvent("paste", { clipboardData, bubbles: true }),
    );
  }, PNG);

  await loaded(page, "Picture without a description");
});

test("a file that only claims to be a picture is refused", async ({ page }) => {
  await newNote(page);
  await page.getByLabel("Picture to add").setInputFiles({
    ...picture,
    buffer: Buffer.from("plain words"),
  });

  await expect(page.getByRole("alert")).toContainText("was not added");
  await expect(page.getByRole("img")).toHaveCount(0);
});
