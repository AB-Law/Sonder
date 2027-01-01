import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** Makes the type "Book", with its one field, by keyboard. */
async function makeBookType(page: Page) {
  await page.getByRole("link", { name: "Types" }).press("Enter");
  await page.getByRole("button", { name: "New type" }).press("Enter");
  await page.getByLabel("Name", { exact: true }).fill("Book");
  await page.keyboard.press("Enter");
  await page
    .getByRole("button", { name: "Add a field to Book" })
    .press("Enter");
  await page.getByLabel("Name", { exact: true }).fill("Author");
  await page.keyboard.press("Enter");
  await expect(
    page.getByRole("list", { name: "Fields of Book" }),
  ).toContainText("Author");
}

test("a book with fields is tagged and found by its topic", async ({
  page,
}) => {
  await signIn(page);
  await page.getByRole("link", { name: "Library" }).press("Enter");
  await makeBookType(page);

  await page.getByRole("link", { name: "Home" }).press("Enter");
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
  // A wide screen opens the note with Details already showing.
  const details = page.getByRole("complementary", { name: "Details" });
  await details.getByLabel("Type").selectOption("Book");
  const author = details.getByLabel("Author");
  await author.fill("A writer");
  await author.press("Enter");
  await expect(details).toContainText("Saved");

  await page.reload();
  await expect(author).toHaveValue("A writer");

  await page.getByRole("link", { name: "City research" }).press("Enter");
  const notes = page.getByRole("list", { name: "Notes" });
  await expect(notes).toContainText("Book · #water");
  await page
    .getByRole("button", { name: /^Topic: City research/ })
    .press("Enter");
  await page.getByRole("button", { name: "Title A to Z" }).press("Enter");
  await page.getByLabel("Label").selectOption("#water");
  await page
    .getByRole("group", { name: "Type" })
    .getByText("Book")
    .press("Enter");
  await expect(notes.getByRole("listitem")).toHaveCount(1);
  await page.getByRole("link", { name: "The Hidden Thames" }).press("Enter");
  await expect(text).toContainText("The Hidden Thames");
});

test("a type is renamed and deleted by keyboard", async ({ page }) => {
  await signIn(page);
  await page.goto("/#library/types");
  const name = `Film ${String(Date.now())}`;
  await page.getByRole("button", { name: "New type" }).press("Enter");
  await page.getByLabel("Name", { exact: true }).fill(name);
  await page.keyboard.press("Enter");

  await page.getByRole("button", { name: `Rename ${name}` }).press("Enter");
  await page.getByLabel("Name", { exact: true }).fill(`${name} seen`);
  await page.keyboard.press("Enter");
  await page
    .getByRole("button", { name: `Delete ${name} seen` })
    .press("Enter");
  await page.getByRole("button", { name: "Delete type" }).press("Enter");

  await expect(page.getByRole("heading", { name: `${name} seen` })).toHaveCount(
    0,
  );
});
