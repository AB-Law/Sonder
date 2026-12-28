import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("INBX-2: a thought is sorted into a story by keyboard", async ({
  page,
}) => {
  await signIn(page);
  const story = `Filing ${String(Date.now())}`;
  const sent = { id: crypto.randomUUID(), name: story, template: "story" };
  expect((await page.request.post("/api/spaces", { data: sent })).ok()).toBe(
    true,
  );

  await page.getByRole("link", { name: "Inbox" }).press("Enter");
  await expect(page.getByRole("heading", { name: "Inbox" })).toBeVisible();
  await page.keyboard.press("c");
  const words = `Who opened the letter first? ${story}`;
  await page.keyboard.type(words);
  await page.keyboard.press("Control+Enter");
  const row = page.getByRole("listitem").filter({ hasText: words });

  await row.getByRole("button", { name: "Sort" }).press("e");
  const dialog = page.getByRole("dialog", { name: "Sort this thought" });
  await dialog
    .getByLabel("Space")
    .selectOption({ label: `${story} (kept separate)` });
  await expect(dialog).toContainText(`It will belong only to ${story}.`);
  await dialog.getByRole("button", { name: "Move to Library" }).press("Enter");
  await expect(row).toBeHidden();

  await page.getByRole("button", { name: "Back to Sonder" }).click();
  await page.getByRole("link", { name: "Library" }).click();
  await page.getByRole("link", { name: words }).click();
  const chip = page.getByRole("button", { name: `Remove from ${story}` });
  // Wide enough that each note opens with its Details beside the text.
  await expect(chip).toBeVisible();
  await chip.press("Enter");
  await expect(page.getByText("Not in a space.")).toBeVisible();
});
