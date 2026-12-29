import { expect, test } from "@playwright/test";
import { signIn } from "./signIn";

/* A browser says a dialog closed a moment after it has. */
test("a dialog asked for as the last one closes stays open", async ({
  page,
}) => {
  await signIn(page);
  const title = `Dialog story ${crypto.randomUUID()}`;
  await page.getByRole("link", { name: "Spaces" }).press("Enter");
  await page.getByRole("button", { name: "New space" }).press("Enter");
  await page.getByRole("dialog").getByLabel("Name").fill(title);
  await page.keyboard.press("Enter");
  await page.getByRole("link", { name: title }).press("Enter");
  const add = page.getByRole("button", { name: "+ Add block" });
  await add.press("Enter");
  await expect(page.getByRole("dialog")).toBeVisible();
  // Cancel and ask again before the browser has said it closed.
  await page.evaluate(async () => {
    const named = (name: string) =>
      [...document.querySelectorAll("button")].find(
        (b) => b.textContent === name,
      );
    named("Cancel")?.click();
    await Promise.resolve(); // React redraws; the close news is still due.
    named("+ Add block")?.click();
  });
  // Let the old news arrive before looking.
  await page.evaluate(
    () => new Promise((done) => requestAnimationFrame(() => setTimeout(done))),
  );
  await expect(page.getByRole("dialog")).toBeVisible();
});
