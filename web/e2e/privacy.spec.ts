import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

// PRIV-5 from the screen: the opt-in is given and withdrawn without a mouse.
test("the cloud is refused, allowed after a warning, then withdrawn", async ({
  page,
}) => {
  await signIn(page);
  await page.goto("/");
  await page.getByRole("button", { name: "New note" }).click();
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type("A private thought");
  const reader = page.getByRole("region", { name: "Who may read it" });
  await expect(reader.getByText("Cloud AI allowed")).toBeVisible();
  const change = reader.getByRole("button", { name: "Change" });
  const choices = page.getByRole("dialog", { name: "Who may read it" });

  await change.press("Enter");
  await expect(choices.getByRole("radio", { name: /Cloud/ })).toBeFocused();
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  await expect(reader.getByText("Local AI only")).toBeVisible();
  await expect(change).toBeFocused();

  await page.keyboard.press("Enter");
  await expect(choices.getByRole("radio", { name: /Local/ })).toBeFocused();
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("Enter");
  const warning = page.getByRole("alertdialog");
  const keep = warning.getByRole("button", { name: "Keep it private" });
  await expect(keep).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(reader.getByText("Local AI only")).toBeVisible();

  await expect(change).toBeFocused();
  await page.keyboard.press("Enter");
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("Enter");
  await warning.getByRole("button", { name: "Allow cloud AI" }).press("Enter");
  await expect(reader.getByText("Cloud AI allowed")).toBeVisible();
});

test("a day is opened to the cloud from its own page", async ({ page }) => {
  await signIn(page);
  await page.goto("/today");
  await expect(page.getByText("No cloud AI reads this")).toBeVisible();
  const details = page.getByRole("complementary", { name: "Details" });
  await expect(details).toBeHidden();

  await page.getByRole("button", { name: "Details" }).press("Enter");
  await expect(
    details.getByText("The usual rule for a journal page."),
  ).toBeVisible();
  await expect(details.getByText("Type", { exact: true })).toBeHidden();
  await details.getByRole("button", { name: "Change" }).press("Enter");
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "Allow cloud AI" }).press("Enter");

  await expect(page.getByText("A cloud AI may read this")).toBeVisible();
});
