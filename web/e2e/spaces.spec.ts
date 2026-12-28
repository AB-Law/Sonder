import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("SPCE-3: a blank space has no status or timeline, by keyboard", async ({
  page,
}) => {
  await signIn(page);
  await page.getByRole("link", { name: "Spaces" }).press("Enter");
  await expect(
    page.getByRole("heading", { name: "Spaces", level: 1 }),
  ).toBeVisible();

  await page.getByRole("button", { name: "New space" }).press("Enter");
  const dialog = page.getByRole("dialog", { name: "New space" });
  // Story is chosen; two steps down the list is Blank.
  await dialog.getByRole("radio", { name: "Story" }).press("ArrowDown");
  await page.keyboard.press("ArrowDown");
  await expect(dialog.getByRole("radio", { name: "Blank" })).toBeChecked();
  await expect(dialog.getByRole("switch")).not.toBeChecked();
  await dialog.getByLabel("Name").fill("Allotment year");
  await page.keyboard.press("Enter");

  const row = page.getByRole("listitem").filter({ hasText: "Allotment year" });
  await expect(row).toBeFocused();
  await expect(row).toContainText("Blank");
  await expect(row).toContainText("0 notes");

  // Nothing on a screen switches these yet, so the server is asked.
  const spaces = await page.request.get("/api/spaces");
  expect(await spaces.json()).toEqual(
    expect.arrayContaining([
      expect.objectContaining({
        name: "Allotment year",
        switches: { status: false, timeline: false },
      }),
    ]),
  );
});
