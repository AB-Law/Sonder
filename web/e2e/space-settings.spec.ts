import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

async function openSpaces(page: Page) {
  await signIn(page);
  await page.getByRole("link", { name: "Spaces" }).press("Enter");
}

test("a space is renamed and gets a new note, all by keyboard", async ({
  page,
}) => {
  await openSpaces(page);
  await page.getByRole("button", { name: "New space" }).press("Enter");
  await page.getByRole("dialog").getByLabel("Name").fill("Settings story");
  await page.keyboard.press("Enter");
  await page.getByRole("link", { name: "Settings story" }).press("Enter");

  const open = page.getByRole("button", { name: "Space settings" });
  await open.press("Enter");
  const settings = page.getByRole("dialog", { name: "Space settings" });
  await settings.getByRole("switch", { name: "Timeline" }).press("Space");
  await expect(
    settings.getByRole("switch", { name: "Timeline" }),
  ).toBeChecked();
  await settings.getByLabel("Name").fill("The Salt Road");
  await settings.getByLabel("Name").press("Enter");
  await expect(settings).toBeHidden();
  await expect(open).toBeFocused();
  await expect(
    page.getByRole("heading", { name: "The Salt Road", level: 1 }),
  ).toBeVisible();

  // A story starts separate, so its new note joins its world.
  await page.getByRole("button", { name: "+ New character" }).press("Enter");
  await expect(page.getByRole("textbox", { name: "Note text" })).toBeFocused();
  await page.keyboard.type("Maya");
  await expect(page.getByText("Saved", { exact: true })).toBeVisible();
  await page.goBack();
  await expect(page.getByRole("link", { name: "Maya" })).toBeVisible();

  // It has a note, so it cannot be removed yet.
  await open.press("Enter");
  await settings.getByRole("button", { name: "Remove space" }).press("Enter");
  const removing = page.getByRole("alertdialog");
  await removing.getByRole("button", { name: "Remove space" }).press("Enter");
  await expect(removing.getByRole("alert")).toContainText("Take the notes out");
});

test("a space is kept separate only after asking, then removed", async ({
  page,
}) => {
  await openSpaces(page);
  await page.getByRole("button", { name: "New space" }).press("Enter");
  const making = page.getByRole("dialog");
  await making.getByLabel("Name").fill("To remove");
  await making.getByRole("switch", { name: "Keep separate" }).press("Space");
  await making.getByLabel("Name").press("Enter");
  await page.getByRole("link", { name: "To remove" }).press("Enter");

  const open = page.getByRole("button", { name: "Space settings" });
  const settings = page.getByRole("dialog", { name: "Space settings" });
  const removing = page.getByRole("alertdialog");
  await open.press("Enter");
  await settings.getByRole("switch", { name: "Keep separate" }).press("Space");
  const asking = page.getByRole("dialog", {
    name: "Keep this space separate?",
  });
  await asking.getByRole("button", { name: "Keep separate" }).press("Enter");
  await expect(page.getByText("Kept separate", { exact: false })).toBeVisible();

  await open.press("Enter");
  await settings.getByRole("button", { name: "Remove space" }).press("Enter");
  await removing.getByRole("button", { name: "Remove space" }).press("Enter");
  await expect(
    page.getByRole("heading", { name: "Spaces", level: 1 }),
  ).toBeVisible();
  await expect(page.getByRole("link", { name: "To remove" })).toHaveCount(0);
});
