import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

async function addEvent(page: Page, name: string) {
  // The last event is stored before its form shuts.
  await expect(page.getByRole("dialog")).toBeHidden();
  await page.getByRole("button", { name: "Add event" }).press("Enter");
  const form = page.getByRole("dialog");
  await form.getByLabel("Name").fill(name);
  return form;
}

/** A new space with its timeline switched on, and nothing on it yet. */
async function openEmptyTimeline(page: Page) {
  const title = `Timeline story ${crypto.randomUUID()}`;
  await signIn(page);
  await page.getByRole("link", { name: "Spaces" }).press("Enter");
  await page.getByRole("button", { name: "New space" }).press("Enter");
  await page.getByRole("dialog").getByLabel("Name").fill(title);
  await page.keyboard.press("Enter");
  await page.getByRole("link", { name: title }).press("Enter");
  await page.getByRole("button", { name: "Space settings" }).press("Enter");
  const settings = page.getByRole("dialog", { name: "Space settings" });
  await settings.getByRole("switch", { name: "Timeline" }).press("Space");
  await settings.getByRole("button", { name: "Done" }).press("Enter");
  await page
    .getByRole("link", { name: "Timeline", exact: true })
    .press("Enter");
  await expect(page.getByText("No events yet")).toBeVisible();
}

test("events are added, ordered and opened by keyboard", async ({ page }) => {
  await openEmptyTimeline(page);

  let form = await addEvent(page, "The river treaty");
  await form.getByRole("textbox", { name: "Date" }).fill("1920");
  await form.getByRole("textbox", { name: "Date" }).press("Enter");
  await expect(
    page.getByRole("button", { name: "Change when The river treaty happens" }),
  ).toBeFocused();

  form = await addEvent(page, "The coup");
  await form.getByRole("radio", { name: "A date" }).press("Space");
  await form.getByRole("textbox", { name: "Date" }).fill("14 October 1912");
  await form.getByRole("textbox", { name: "Date" }).press("Enter");

  form = await addEvent(page, "The winter march");
  await form.getByRole("combobox", { name: "Event" }).selectOption("The coup");
  await form.getByLabel("How you say it").fill("the winter after the coup");
  await form.getByLabel("How you say it").press("Enter");

  const names = page.getByRole("list", { name: "Events" }).getByRole("heading");
  await expect(names).toHaveText([
    "The coup",
    "The winter march",
    "The river treaty",
  ]);

  // The coup cannot sit after what sits after it.
  await page
    .getByRole("button", { name: "Change when The coup happens" })
    .press("Enter");
  await form
    .getByRole("radio", { name: "Before or after another event" })
    .press("Space");
  await form
    .getByRole("combobox", { name: "Event" })
    .selectOption("The winter march");
  await form.getByRole("button", { name: "Save" }).press("Enter");
  await expect(form.getByRole("alert")).toContainText("makes a circle");
  await page.keyboard.press("Escape");

  await page.reload();
  await expect(names).toHaveText([
    "The coup",
    "The winter march",
    "The river treaty",
  ]);
});
