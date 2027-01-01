import type { Page } from "@playwright/test";

const STORY = ["Character", "Place", "Plotline", "Theme"];

/** Sets up a separate space with a story's kinds of notes, by keyboard. */
export async function newStory(page: Page, name: string) {
  await page.getByRole("button", { name: "New space" }).press("Enter");
  const dialog = page.getByRole("dialog", { name: "New space" });
  await dialog.getByLabel("Name").fill(name);
  const kinds = dialog.getByLabel("What goes in it?");
  for (const kind of STORY) {
    await kinds.fill(kind);
    await kinds.press("Enter");
  }
  await dialog.getByRole("switch", { name: "Keep separate" }).press("Space");
  await dialog.getByLabel("Name").press("Enter");
}
