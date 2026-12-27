import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("a book with fields is tagged and found in a collection", async ({
  page,
}) => {
  await signIn(page);
  await page.getByRole("link", { name: "Library" }).press("Enter");
  await page.getByRole("link", { name: "Types" }).press("Enter");

  await page.getByRole("button", { name: "New type" }).press("Enter");
  await page.getByLabel("Name").fill("Book");
  await page.keyboard.press("Enter");
  await page
    .getByRole("button", { name: "Add a field to Book" })
    .press("Enter");
  await page.getByLabel("Name").fill("Author");
  await page.keyboard.press("Enter");
  await expect(
    page.getByRole("list", { name: "Fields of Book" }),
  ).toContainText("Author");

  await page.getByRole("button", { name: "Back to Sonder" }).press("Enter");
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type("The Hidden Thames");
  await expect(page.getByRole("status")).toHaveText("Saved");

  const add = page.getByRole("textbox", { name: /^Add a topic/ });
  await add.fill("City research");
  await add.press("Enter");
  await expect(page.getByRole("link", { name: "City research" })).toBeVisible();
  await add.fill("#water");
  await add.press("Enter");
  await expect(
    page.getByRole("button", { name: "Remove label water" }),
  ).toBeVisible();

  await page.getByRole("button", { name: "Details" }).press("Enter");
  const details = page.getByRole("complementary", { name: "Details" });
  await details.getByLabel("Type").selectOption("Book");
  const author = details.getByLabel("Author");
  await author.fill("A writer");
  await author.press("Enter");
  await expect(details).toContainText("Saved");

  await page.reload();
  await page.getByRole("button", { name: "Details" }).press("Enter");
  await expect(author).toHaveValue("A writer");

  await page.getByRole("link", { name: "City research" }).press("Enter");
  const notes = page.getByRole("list", { name: "Notes" });
  await expect(notes).toContainText("Book · #water");
  await page.getByRole("button", { name: "All notes" }).press("Enter");
  await page.getByLabel("Order").selectOption("Title A to Z");
  await page.getByLabel("Label").selectOption("#water");
  await page.getByLabel("Type").selectOption("Book");
  await expect(notes.getByRole("listitem")).toHaveCount(1);
  await page.getByRole("link", { name: "The Hidden Thames" }).press("Enter");
  await expect(text).toContainText("The Hidden Thames");
});
