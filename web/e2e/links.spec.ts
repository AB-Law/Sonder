import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("a note linked with @ by keyboard lists the link back", async ({
  page,
}) => {
  await signIn(page);
  const text = page.getByRole("textbox", { name: "Note text" });
  const saved = page.getByRole("status");
  const name = `Old survey map ${String(Date.now())}`;

  await page.getByRole("button", { name: "New note" }).press("Enter");
  await expect(text).toBeFocused();
  await page.keyboard.type(name);
  await expect(saved).toHaveText("Saved");
  const target = new URL(page.url()).pathname.replace("/notes/", "");

  await page.getByRole("button", { name: "← Home" }).click();
  await page.getByRole("button", { name: "New note" }).press("Enter");
  await expect(text).toBeFocused();
  await page.keyboard.type("Rivers");
  await page.keyboard.press("Enter");
  await page.keyboard.type(`See @${name.slice(4)}`);
  await expect(page.getByRole("option", { name })).toBeVisible();
  await page.keyboard.press("Enter");
  await expect(text.getByRole("link", { name })).toBeVisible();

  await expect
    .poll(async () => {
      const reply = await page.request.get(`/api/notes/${target}/backlinks`);
      return reply.text();
    })
    .toContain(`See ${name}`);

  await page.reload();
  await text.getByRole("link", { name }).click();
  await expect(page).toHaveURL(new RegExp(target));
  await expect(text).toContainText(name);

  // The target lists the note back, and the keyboard opens it.
  const source = page
    .getByRole("complementary", { name: "Details" })
    .getByRole("link", { name: "Rivers" })
    .first();
  await expect(page.getByText(`“See ${name}” just now`)).toBeVisible();
  await source.press("Enter");
  await expect(text).toContainText(`See ${name}`);
});
