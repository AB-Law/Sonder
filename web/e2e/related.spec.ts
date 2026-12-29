import { execFileSync } from "node:child_process";

import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** There is no model here, so what one would say is stored directly. */
function relate(note: string, other: string) {
  execFileSync(
    "uv",
    ["run", "--frozen", "python", "-m", "tests.e2e_related", note, other],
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

test("a related note is rejected, brought back and opened by keyboard", async ({
  page,
}) => {
  await signIn(page);
  const stamp = String(Date.now());
  const name = `The Fleet was bricked over ${stamp}`;
  const other = await write(page, name);
  const note = await write(page, `The road covers the river ${stamp}`);
  relate(note, other);
  await page.reload();

  const details = page.getByRole("complementary", { name: "Details" });
  await expect(
    details.getByText("Both are about rivers under roads."),
  ).toBeVisible();
  const reject = details.getByRole("button", { name: `Not related: ${name}` });
  await reject.press("Enter");
  const undo = details.getByRole("button", { name: "Undo" });
  await expect(undo).toBeFocused();
  await undo.press("Enter");
  await expect(reject).toBeVisible();

  await details.getByRole("link", { name }).press("Enter");
  await expect(page.getByRole("textbox", { name: "Note text" })).toContainText(
    name,
  );
});
