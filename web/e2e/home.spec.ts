import { expect, test, type Page } from "@playwright/test";

import { connect } from "./connect";
import { signIn } from "./signIn";

/*
 * HOME-4, the new account, is in account.spec.ts, which registers it. Unfinished
 * ideas need days to pass, so HomeScreen.test.tsx covers their rows.
 */

/** Removes today's page, so it can be seen before anything is written in it. */
async function clearToday(page: Page) {
  await page.request.put("/api/preferences", {
    data: { theme: "system", time_zone: "UTC" },
  });
  const opened = await page.request.put("/api/daily-pages/today");
  expect(opened.ok()).toBe(true);
  const noteId = /"note_id":"([0-9a-f-]+)"/.exec(await opened.text())?.[1];
  expect(noteId).toBeDefined();
  const removed = await page.request.delete(`/api/notes/${noteId ?? ""}`);
  expect(removed.ok()).toBe(true);
}

/* HOME-10. */
test("today's page opens from Home, before and after writing in it", async ({
  page,
}) => {
  await signIn(page);
  await clearToday(page);
  await page.goto("/");
  await expect(page.getByText("Nothing written today yet.")).toBeVisible();

  await page.getByRole("link", { name: "Start today’s page" }).press("Enter");
  await expect(page).toHaveURL(/\/today$/);
  const text = page.getByRole("textbox", { name: "Page text" });
  await text.click();
  const line = `Past the river ${String(Date.now())}`;
  await page.keyboard.type(line);

  // Leave at once, so that leaving has to save it.
  const menu = page.getByRole("navigation", { name: "Main" });
  await menu.getByRole("link", { name: "Home" }).press("Enter");
  const today = page.getByRole("region", { name: /day, \d/ });
  await expect(today.getByText(line)).toBeVisible();
  await today.getByRole("link", { name: "Open today’s page" }).press("Enter");
  await expect(text).toHaveText(line);
});

/* HOME-5. */
test("each row of recent work opens its note, by keyboard", async ({
  page,
}) => {
  await signIn(page);
  const name = `Lock keeper ${String(Date.now())}`;
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type(name);
  await expect(page.getByRole("status")).toHaveText("Saved");

  await page.getByRole("button", { name: "← Home" }).press("Enter");
  const recent = page.getByRole("region", { name: "Recent work" });
  await recent.getByRole("link", { name }).press("Enter");
  await expect(page).toHaveURL(/\/notes\/[0-9a-f-]{36}$/);
  await expect(text).toHaveText(name);
});

/* HOME-6, what is shown: the newest connection, and the way to "Me". */
test("a connection is on Home and leads to Me", async ({ page }) => {
  await signIn(page);
  const stamp = String(Date.now());
  const ids: string[] = [];
  for (const line of [`Covered river ${stamp}`, `Unsaid house ${stamp}`]) {
    await page.goto("/");
    await page.getByRole("button", { name: "New note" }).press("Enter");
    const text = page.getByRole("textbox", { name: "Note text" });
    await expect(text).toBeFocused();
    await page.keyboard.type(line);
    await expect(page.getByRole("status").first()).toHaveText("Saved");
    ids.push(new URL(page.url()).pathname.replace("/notes/", ""));
  }
  const reason = `Both hide something ${stamp}`;
  connect(ids[0] ?? "", ids[1] ?? "", reason);

  await page.goto("/");
  const found = page.getByRole("region", { name: "Connections" });
  await expect(found.getByText(reason)).toBeVisible();
  await found.getByRole("link", { name: /All connections/ }).press("Enter");
  await expect(page.getByRole("article", { name: reason })).toBeVisible();
});
