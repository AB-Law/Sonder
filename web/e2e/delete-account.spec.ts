import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

// The password of the account that signIn.ts makes.
const PASSWORD = "a short sentence works";

test("HOST-8: download, then delete the account, by keyboard", async ({
  page,
}) => {
  await signIn(page);
  await page.getByRole("link", { name: "Settings" }).press("Enter");

  for (const format of ["Markdown", "JSON"]) {
    const started = page.waitForEvent("download");
    await page
      .getByRole("link", { name: `Download as ${format}` })
      .press("Enter");
    const file = await started;
    expect(file.suggestedFilename()).toMatch(/^sonder-\w+-[\d-]+\.zip$/);
  }

  await page.getByRole("button", { name: "Delete account…" }).press("Enter");
  const dialog = page.getByRole("alertdialog", {
    name: "Delete your account?",
  });
  await dialog.getByLabel("Your password").fill("not the password");
  await page.keyboard.press("Enter");
  await expect(dialog.getByRole("alert")).toContainText("not your password");

  await dialog.getByLabel("Your password").fill(PASSWORD);
  await page.keyboard.press("Enter");

  // With no account left, the front page offers to make one.
  await expect(
    page.getByRole("banner").getByRole("link", { name: "Create account" }),
  ).toBeVisible();
});
