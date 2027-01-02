import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** Saves what is in the box, and reads back what the server stored. */
async function saveAndRead(page: Page) {
  const answered = page.waitForResponse("**/api/inbox");
  await page.keyboard.press("Control+Enter");
  const sent = (await answered).request().postData() ?? "";
  const noteId = /"note_id":"([0-9a-f-]+)"/.exec(sent)?.[1] ?? "";
  await expect(page.getByText("Saved to the Inbox")).toBeVisible();
  return await (await page.request.get(`/api/notes/${noteId}`)).text();
}

/* INBX-1. */
test("a thought is captured by keyboard with no questions", async ({
  page,
}) => {
  await signIn(page);
  const button = page.getByRole("button", { name: "Capture", exact: true });
  await expect(button).toBeVisible();
  const box = page.getByRole("textbox", { name: "Your thought" });

  await page.keyboard.press("c");
  await expect(box).toBeFocused();
  await expect(box).toHaveValue("");
  await page.keyboard.type("What if the river had a name?");

  expect(await saveAndRead(page)).toContain("What if the river had a name?");
  await expect(page.getByRole("dialog")).toBeHidden();

  // While writing, C is just a letter, and the longer shortcut still works.
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type("canal");
  await expect(page.getByRole("dialog")).toBeHidden();
  await page.keyboard.press("Control+Shift+Space");
  await expect(box).toBeFocused();
  await page.keyboard.type("Ask about the survey.");

  expect(await saveAndRead(page)).toContain("Ask about the survey.");
  await expect(text).toBeFocused();
  await expect(text).toHaveText("canal");
});

test("a thought captured offline reaches the Inbox later", async ({
  page,
  context,
}) => {
  await signIn(page);
  await page.goto("/#inbox");
  await expect(page.getByRole("heading", { name: "Inbox" })).toBeVisible();
  await context.setOffline(true);
  await page.keyboard.press("c");
  await page.keyboard.type("Thought in a tunnel");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText(/^Kept on this device/)).toBeVisible();

  await context.setOffline(false);
  await expect(
    page.getByRole("listitem").filter({ hasText: "Thought in a tunnel" }),
  ).toBeVisible();
});
