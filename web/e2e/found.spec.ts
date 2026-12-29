import { execFileSync } from "node:child_process";

import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** There is no model here, so what one would find is stored directly. */
function read(...notes: string[]) {
  execFileSync(
    "uv",
    ["run", "--frozen", "python", "-m", "tests.e2e_findings", ...notes],
    { cwd: "../server" },
  );
}

async function write(page: Page, ...lines: string[]) {
  await page.goto("/");
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  for (const line of lines) {
    await page.keyboard.type(line);
    await page.keyboard.press("Enter");
  }
  await expect(page.getByRole("status").first()).toHaveText("Saved");
  return new URL(page.url()).pathname.replace("/notes/", "");
}

test("what AI found is answered by keyboard, and a no survives an edit", async ({
  page,
}) => {
  await signIn(page);
  const name = `Survey map ${String(Date.now())}`;
  const target = await write(page, name);
  const note = await write(page, "Rivers", "Ada Okafor saw the map.");
  read(note, target);
  await page.reload();

  const details = page.getByRole("complementary", { name: "Details" });
  const remove = details.getByRole("button", {
    name: `Remove link to ${name}`,
  });
  await remove.press("Enter");
  const undo = details.getByRole("button", { name: "Undo" });
  await expect(undo).toBeFocused();
  await undo.press("Enter");
  await expect(remove).toBeVisible();
  await remove.press("Enter");
  await details
    .getByRole("button", { name: "Reject Ada Okafor" })
    .press("Enter");
  await expect(details.getByText("Removed.", { exact: true })).toBeVisible();

  const text = page.getByRole("textbox", { name: "Note text" });
  await text.press("Control+End");
  await page.keyboard.type("She left.");
  await expect(page.getByRole("status").first()).toHaveText("Saved");
  // AI reads it again, and finds the same things.
  read(note, target);
  await page.reload();

  // No worker runs here, so no job says where AI is.
  await expect(details.getByText(/AI has not read/)).toBeVisible();
  await expect(remove).toBeHidden();
  await expect(
    details.getByRole("button", { name: "Reject Ada Okafor" }),
  ).toBeHidden();
});

test("a found person becomes a note only when asked", async ({ page }) => {
  await signIn(page);
  const target = await write(page, `Market ${String(Date.now())}`);
  const note = await write(page, "Roads", "Ada Okafor lives here.");
  read(note, target);
  await page.reload();
  const details = page.getByRole("complementary", { name: "Details" });

  await details
    .getByRole("button", { name: "Make a note for Ada Okafor" })
    .press("Enter");

  await expect(
    details.getByText("Note made for Ada Okafor, and linked."),
  ).toBeVisible();
  await details.getByRole("link", { name: "Open it" }).press("Enter");
  await expect(page.getByRole("textbox", { name: "Note text" })).toContainText(
    "Ada Okafor",
  );
});

test("a doubtful match is asked, answered by keyboard and undone", async ({
  page,
}) => {
  await signIn(page);
  const stamp = String(Date.now());
  const target = await write(page, `Canal map ${stamp}`);
  const person = `Ada ${stamp}`;
  const asked = await write(page, person);
  const note = await write(page, "Walks", "Ada Okafor went along the canal.");
  read(note, target, asked);
  await page.reload();

  const details = page.getByRole("complementary", { name: "Details" });
  const yes = details.getByRole("button", {
    name: `Yes, link it to ${person}`,
  });
  await yes.press("Enter");
  await expect(details.getByText(`Linked to ${person}.`)).toBeVisible();
  const undo = details.getByRole("button", { name: "Undo" });
  await expect(undo).toBeFocused();
  await undo.press("Enter");
  await details
    .getByRole("button", { name: `No, this is not ${person}` })
    .press("Enter");
  await expect(details.getByText("Not linked.")).toBeVisible();
  await page.reload();

  await expect(details.getByText("Ada Okafor").first()).toBeVisible();
  await expect(yes).toHaveCount(0);
});
