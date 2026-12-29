import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("a note is marked canon, and switching labels off keeps the mark", async ({
  page,
}) => {
  const title = `Status story ${crypto.randomUUID()}`;
  await signIn(page);
  await page.getByRole("link", { name: "Spaces" }).press("Enter");
  await page.getByRole("button", { name: "New space" }).press("Enter");
  await page.getByRole("dialog").getByLabel("Name").fill(title);
  await page.keyboard.press("Enter");
  await page.getByRole("link", { name: title }).press("Enter");

  const settings = page.getByRole("button", { name: "Space settings" });
  const labels = page.getByRole("switch", { name: /Status labels/ });
  await settings.press("Enter");
  await labels.press("Space");
  await expect(labels).toBeChecked();
  await page.keyboard.press("Escape");

  await page.getByRole("button", { name: "+ New character" }).press("Enter");
  await page
    .getByRole("textbox", { name: "Note text" })
    .pressSequentially("Maya");
  const status = page.getByRole("combobox", { name: "Status" });
  await status.selectOption("canon");
  await expect(page.getByText("Settled. This is how it is.")).toBeVisible();
  await page.screenshot({ path: "test-results/status-note.png" });

  await page.goBack();
  const row = page.getByRole("listitem").filter({ hasText: "Maya" });
  await expect(row.getByText("Canon")).toBeVisible();
  await page.screenshot({ path: "test-results/status-space.png" });

  await settings.press("Enter");
  await labels.press("Space");
  await expect(labels).not.toBeChecked();
  await page.keyboard.press("Escape");
  await expect(row.getByText("Canon")).toBeHidden();

  await settings.press("Enter");
  await labels.press("Space");
  await page.keyboard.press("Escape");
  await expect(row.getByText("Canon")).toBeVisible();
});
