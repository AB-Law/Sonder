import { expect, test } from "@playwright/test";

import { newStory } from "./newSpace";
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
  // Nothing is picked for you.
  await expect(dialog.getByRole("switch", { checked: true })).toHaveCount(0);
  await dialog.getByLabel("Name").fill("Allotment year");
  await page.keyboard.press("Enter");

  const row = page.getByRole("listitem").filter({ hasText: "Allotment year" });
  await expect(row).toBeFocused();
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

test("what a space is about and holds is changed in its settings", async ({
  page,
}) => {
  const title = `Own kinds ${crypto.randomUUID()}`;
  await signIn(page);
  await page.getByRole("link", { name: "Spaces" }).press("Enter");
  await newStory(page, title);
  await page.getByRole("link", { name: title }).press("Enter");

  await page.getByRole("button", { name: "Space settings" }).press("Enter");
  const settings = page.getByRole("dialog", { name: "Space settings" });
  await settings.getByLabel("What are you building?").fill("A harbour tale.");
  const kinds = settings.getByLabel("What goes in it?");
  await kinds.fill("Clue");
  await kinds.press("Enter");
  await expect(
    settings.getByRole("button", { name: "Remove Clue" }),
  ).toBeVisible();
  await settings.getByRole("button", { name: "Remove Theme" }).press("Enter");
  await expect(
    settings.getByRole("button", { name: "Remove Theme" }),
  ).toHaveCount(0);
  await settings.getByRole("button", { name: "Done" }).press("Enter");

  await page.reload();
  await expect(page.getByText("A harbour tale.")).toBeVisible();
  await expect(page.getByRole("heading", { level: 2 })).toHaveText([
    "Characters",
    "Places",
    "Plotlines",
    "Clue",
  ]);
});
