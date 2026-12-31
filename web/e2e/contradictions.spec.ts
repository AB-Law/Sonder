import { execFileSync } from "node:child_process";

import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** There is no model here, so what one would find is stored directly. */
function state(note: string, other: string) {
  execFileSync(
    "uv",
    [
      "run",
      "--frozen",
      "python",
      "-m",
      "tests.e2e_contradictions",
      note,
      other,
    ],
    { cwd: "../server" },
  );
}

/** A canon character of the space that is open. */
async function canonNote(page: Page, line: string) {
  await page.getByRole("button", { name: "+ New character" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type(line);
  await expect(page.getByRole("status").first()).toHaveText("Saved");
  await page.getByRole("combobox", { name: "Status" }).selectOption("canon");
  await expect(page.getByText("Settled. This is how it is.")).toBeVisible();
  return new URL(page.url()).pathname.replace("/notes/", "");
}

test("a warning is answered on the note, by keyboard alone", async ({
  page,
}) => {
  const stamp = String(Date.now());
  await signIn(page);
  await page.getByRole("link", { name: "Spaces" }).press("Enter");
  await page.getByRole("button", { name: "New space" }).press("Enter");
  await page.getByRole("dialog").getByLabel("Name").fill(`Salt ${stamp}`);
  await page.keyboard.press("Enter");
  await page.getByRole("link", { name: `Salt ${stamp}` }).press("Enter");
  await page.getByRole("button", { name: "Space settings" }).press("Enter");
  await page.getByRole("switch", { name: /Status labels/ }).press("Space");
  await page.keyboard.press("Escape");

  const dead = `The minister was dead by the frost ${stamp}`;
  const other = await canonNote(page, dead);
  await page.goBack();
  const note = await canonNote(page, `Walk on, the minister said ${stamp}`);
  state(note, other);
  await page.reload();

  const warning = page.getByRole("complementary", {
    name: "Possible contradiction",
  });
  await expect(warning).toContainText(dead);
  await page.screenshot({ path: "test-results/contradiction.png" });

  await warning
    .getByRole("button", { name: "Not a contradiction" })
    .press("Enter");
  const undo = page.getByRole("button", { name: "Undo" });
  await expect(undo).toBeFocused();
  await undo.press("Enter");
  await expect(warning).toBeVisible();

  const status = page.getByRole("combobox", { name: "Status" });
  await warning
    .getByRole("button", { name: "Make this note a draft" })
    .press("Enter");
  await expect(status).toHaveValue("draft");
  await expect(undo).toBeFocused();
  await undo.press("Enter");
  await expect(status).toHaveValue("canon");
  await expect(warning).toBeVisible();
});
