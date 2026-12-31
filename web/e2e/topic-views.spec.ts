import { execFileSync } from "node:child_process";

import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** There is no model here, so what one would find is stored directly. */
function state(topic: string, ...notes: string[]) {
  execFileSync(
    "uv",
    [
      "run",
      "--frozen",
      "python",
      "-m",
      "tests.e2e_topic_views",
      topic,
      ...notes,
    ],
    { cwd: "../server" },
  );
}

async function write(page: Page, line: string) {
  await page.goto("/");
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type(line);
  await expect(page.getByRole("status").first()).toHaveText("Saved");
  return new URL(page.url()).pathname.replace("/notes/", "");
}

test("each view opens its paragraph, by keyboard alone", async ({ page }) => {
  await signIn(page);
  const stamp = String(Date.now());
  const topic = `Working from home ${stamp}`;
  const elsewhere = `Remote weeks help me focus ${stamp}`;
  const note = await write(page, topic);
  const other = await write(page, elsewhere);
  state(note, note, other);
  await page.goto(`/notes/${note}`);

  const details = page.getByRole("complementary", { name: "Details" });
  const views = details.getByRole("region", { name: "Your views over time" });
  const reject = views.getByRole("button", { name: /^Not my view/ });
  await expect(reject).toHaveCount(2);
  await reject.first().press("Enter");
  const undo = views.getByRole("button", { name: "Undo" });
  await expect(undo).toBeFocused();
  await undo.press("Enter");
  await expect(reject.first()).toBeFocused();

  const text = page.getByRole("textbox", { name: "Note text" });
  await views.getByRole("button", { name: `“${topic}”` }).press("Enter");
  await expect(text.locator(".note-found")).toHaveText(topic);
  // The editor takes the keyboard a moment after it marks the paragraph.
  await expect(text).toBeFocused();
  await views.getByRole("link", { name: `“${elsewhere}”` }).press("Enter");
  await expect(text.locator(".note-found")).toHaveText(elsewhere);
  await expect(page).toHaveURL(new RegExp(`/notes/${other}#paragraph-`));
});

test("a topic with no views shows nothing extra", async ({ page }) => {
  await signIn(page);
  const note = await write(page, `Nothing said yet ${String(Date.now())}`);
  const read = page.waitForResponse(`**/api/notes/${note}/views`);
  await page.reload();
  await read;

  const details = page.getByRole("complementary", { name: "Details" });
  await expect(
    details.getByRole("heading", { name: "Related notes" }),
  ).toBeVisible();
  await expect(details.getByText("Your views")).toHaveCount(0);
});
