import { execFileSync } from "node:child_process";

import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** There is no model here, so what one would ask is stored directly. */
function ask(person: string, ...notes: string[]) {
  execFileSync(
    "uv",
    ["run", "--frozen", "python", "-m", "tests.e2e_review", person, ...notes],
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

test("two items are answered, undone and split apart by keyboard", async ({
  page,
}) => {
  await signIn(page);
  const person = `Rosa${String(Date.now())}`;
  const full = await write(page, "Rivers", `${person} Lane spoke.`);
  const short = await write(page, "Walks", `${person} walked.`);
  ask(person, full, short);
  await page.goto("/");

  await page
    .getByRole("navigation", { name: "Main" })
    .getByRole("link", { name: "Review" })
    .press("Enter");

  const question = page.getByRole("heading", {
    name: "Are these the same person?",
  });
  const card = page.getByRole("article").filter({ hasText: person });
  // Other tests leave questions of their own, so skip to this one.
  await expect(question.or(page.getByText("Nothing to decide"))).toBeVisible();
  while (!(await card.isVisible())) {
    await page.getByRole("button", { name: "Skip for now" }).press("Enter");
  }

  await expect(card).toContainText("Both are about the same walk.");

  await page.keyboard.press("a");
  await expect(page.getByText("Approved.")).toBeVisible();
  await expect(card).toBeHidden();
  await page.keyboard.press("u");
  await expect(page.getByText("Approved.")).toBeHidden();
  await expect(card).toBeVisible();

  await page.getByRole("button", { name: /^Approve/ }).press("Enter");
  await expect(card).toBeHidden();
  await page.getByRole("button", { name: "Decided" }).press("Enter");
  const title = `“${person}” and “${person} Lane” are one`;
  await page
    .getByRole("button", { name: `Split apart: ${title}` })
    .press("Enter");
  await expect(page.getByText(/Every mention is back/)).toBeVisible();
});
