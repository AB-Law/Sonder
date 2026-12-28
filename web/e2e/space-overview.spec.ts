import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

function headings(page: Page) {
  return page.getByRole("heading", { level: 2 });
}

test("a space's blocks are arranged, removed and added by keyboard", async ({
  page,
}) => {
  await signIn(page);
  await page.getByRole("link", { name: "Spaces" }).press("Enter");
  await page.getByRole("button", { name: "New space" }).press("Enter");
  await page.getByRole("dialog").getByLabel("Name").fill("Overview story");
  await page.keyboard.press("Enter");

  await page.getByRole("link", { name: "Overview story" }).press("Enter");
  await expect(
    page.getByRole("heading", { name: "Overview story", level: 1 }),
  ).toBeVisible();
  const blocks = headings(page);
  await expect(blocks).toHaveText([
    "Characters",
    "Places",
    "Plotlines",
    "Themes",
  ]);
  await expect(page.getByText("No character yet.")).toBeVisible();

  await page.getByRole("button", { name: "Arrange" }).press("Enter");
  const down = page.getByRole("button", { name: "Move down Characters" });
  await down.press("Enter");
  await expect(page.getByText("Characters is now 2 of 4")).toBeVisible();
  await expect(down).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByText("Characters is now 3 of 4")).toBeVisible();

  await page.getByRole("button", { name: "Remove Themes" }).press("Enter");
  await expect(page.getByRole("button", { name: "Undo" })).toBeFocused();
  await expect(blocks).toHaveText(["Places", "Plotlines", "Characters"]);

  await page.getByRole("button", { name: "+ Add block" }).press("Enter");
  const picker = page.getByRole("dialog", { name: "Add a block" });
  await picker.getByRole("button", { name: "Themes" }).press("Enter");
  await expect(page.getByText("Added Themes")).toBeVisible();

  // The order is stored, so it is the same after a reload.
  await page.reload();
  await expect(blocks).toHaveText([
    "Places",
    "Plotlines",
    "Characters",
    "Themes",
  ]);
});
