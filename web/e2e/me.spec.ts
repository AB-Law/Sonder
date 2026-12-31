import { expect, test, type Page } from "@playwright/test";

import { connect } from "./connect";
import { signIn } from "./signIn";

async function write(page: Page, line: string) {
  await page.goto("/");
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type(line);
  await expect(page.getByRole("status").first()).toHaveText("Saved");
  return new URL(page.url()).pathname.replace("/notes/", "");
}

test("a connection is kept, rejected, brought back and opened by keyboard", async ({
  page,
}) => {
  await signIn(page);
  const stamp = String(Date.now());
  const name = `The river was covered ${stamp}`;
  const first = await write(page, name);
  const second = await write(page, `I stopped mentioning it ${stamp}`);
  const reason = `Both cover something up ${stamp}`;
  connect(first, second, reason);

  await page.goto("/#library");
  await page.getByRole("link", { name: "Me", exact: true }).press("Enter");

  const card = page.getByRole("article", { name: reason });
  await card.getByRole("button", { name: "Keep" }).press("Enter");
  const undo = page.getByRole("button", { name: "Undo" });
  await expect(undo).toBeFocused();
  await expect(card).toBeHidden();

  await page.getByRole("button", { name: /^Kept/ }).press("Enter");
  await card.getByRole("button", { name: "Remove" }).press("Enter");
  await expect(page.getByText("It will not be suggested again")).toBeVisible();
  await expect(card).toBeHidden();
  await expect(undo).toBeFocused();
  await undo.press("Enter");
  await expect(card).toBeVisible();

  await card.getByRole("link", { name }).press("Enter");
  await expect(page.getByRole("textbox", { name: "Note text" })).toContainText(
    name,
  );
});
