import { execFileSync } from "node:child_process";

import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** The real worker, with a pretend model: see server/tests/journeys. */
function work() {
  execFileSync(
    "uv",
    ["run", "--frozen", "python", "-m", "tests.journeys.browser_worker"],
    { cwd: "../server", timeout: 60_000 },
  );
}

async function write(page: Page, line: string) {
  await page.goto("/");
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type(line);
  await expect(page.getByRole("status").first()).toHaveText("Saved");
}

test("a connection you kept is still there after everything is read again", async ({
  page,
}) => {
  // The worker runs twice, and reads every note the earlier specs left.
  test.slow();
  await signIn(page);
  const stamp = String(Date.now());
  const first = `I keep putting off Leeds ${stamp}`;
  await write(page, first);
  await write(page, `Boxes for Leeds are still empty ${stamp}`);
  work();

  await page.goto("/#library/me");
  const card = page
    .getByRole("article", { name: "Both are about Leeds." })
    .filter({ hasText: first });
  await card.getByRole("button", { name: "Keep" }).press("Enter");
  await expect(card).toBeHidden();

  await page.goto("/#preferences/ai");
  await page.getByRole("link", { name: "See what it takes" }).press("Enter");
  await page.getByRole("button", { name: "Start reading" }).press("Enter");
  await expect(
    page.getByRole("heading", { name: "Reading your notes" }),
  ).toBeVisible();
  work();
  await expect(
    page.getByRole("heading", { name: "What would change" }),
  ).toBeVisible();

  await page
    .getByRole("button", { name: "Use the new results" })
    .press("Enter");
  await page
    .getByRole("alertdialog")
    .getByRole("button", { name: "Use the new results" })
    .press("Enter");
  await expect(
    page.getByRole("heading", { name: "You are using the new results" }),
  ).toBeVisible();

  await page.goto("/#library/me");
  await page.getByRole("button", { name: /^Kept/ }).press("Enter");
  await expect(card).toBeVisible();
});
