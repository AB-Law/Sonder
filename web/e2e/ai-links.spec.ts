import { execFileSync } from "node:child_process";

import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** The real worker, with a pretend model: see server/tests/journeys. */
function readSavedNotes() {
  execFileSync(
    "uv",
    ["run", "--frozen", "python", "-m", "tests.journeys.browser_worker"],
    { cwd: "../server", timeout: 60_000 },
  );
}

async function write(page: Page, ...lines: string[]) {
  await page.goto("/");
  await page.getByRole("button", { name: "New note" }).press("Enter");
  await expect(page.getByRole("textbox", { name: "Note text" })).toBeFocused();
  for (const [index, line] of lines.entries()) {
    if (index > 0) await page.keyboard.press("Enter");
    await page.keyboard.type(line);
  }
  await expect(page.getByRole("status")).toHaveText("Saved");
  return new URL(page.url()).pathname.replace("/notes/", "");
}

async function linkedTo(page: Page, noteId: string) {
  const reply = await page.request.get(`/api/notes/${noteId}/backlinks`);
  return reply.text();
}

// The editor once removed AI links on the next save, and for good.
test("a link AI made is still there after the note is edited", async ({
  page,
}) => {
  await signIn(page);
  const harbour = `Harbour ${String(Date.now())}`;
  const other = await write(page, harbour);
  const priya = await write(page, "Priya", "Priya plays the violin.");
  const lunch = await write(page, "Lunch with Priya and her violin");

  readSavedNotes();
  expect(await linkedTo(page, priya)).toContain(lunch);

  // Adding a link of your own makes the editor tidy the note's links.
  await page.goto(`/notes/${lunch}`);
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toContainText("Lunch with Priya");
  await text.press("Control+End");
  await page.keyboard.press("Enter");
  await page.keyboard.type(`Then @${harbour}`);
  await expect(page.getByRole("option", { name: harbour })).toBeVisible();
  await page.keyboard.press("Enter");
  await expect.poll(() => linkedTo(page, other)).toContain(lunch);

  expect(await linkedTo(page, priya)).toContain(lunch);
  await page.goto(`/notes/${priya}`);
  await expect(
    page
      .getByRole("complementary", { name: "Details" })
      .getByRole("link", { name: "Lunch with Priya and her violin" }),
  ).toBeVisible();
});
