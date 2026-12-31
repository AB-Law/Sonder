import { execFileSync } from "node:child_process";

import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** There is no model here, so what one would find is stored directly. */
function read(person: string, note: string, target: string) {
  execFileSync(
    "uv",
    ["run", "--frozen", "python", "-m", "tests.e2e_findings", note, target],
    { cwd: "../server", env: { ...process.env, E2E_PERSON: person } },
  );
}

async function createNote(page: Page, words: string): Promise<string> {
  const id = crypto.randomUUID();
  const paragraph = {
    type: "paragraph",
    attrs: { id: crypto.randomUUID() },
    content: [{ type: "text", text: words }],
  };
  const made = await page.request.post("/api/notes", {
    data: {
      note_id: id,
      version_id: crypto.randomUUID(),
      content: { type: "doc", content: [paragraph] },
    },
  });
  expect(made.ok()).toBe(true);
  return id;
}

test("GRPH-7: a find shows only once switched on, and opens its sentence", async ({
  page,
}) => {
  await signIn(page);
  const stamp = String(Date.now());
  const person = `Noor ${stamp}`;
  const words = `${person} keeps the old maps.`;
  const note = await createNote(page, words);
  const target = await createNote(page, `Maps ${stamp}`);
  read(person, note, target);
  await page.goto(`/#explore/${note}`);

  const find = page.getByRole("button", { name: `${person}, found person` });
  const shown = page.getByRole("switch", { name: "Show what AI found" });
  await expect(page.locator(".graph-dot")).toHaveCount(2);
  await expect(shown).not.toBeChecked();
  await expect(find).toBeHidden();

  await shown.press("Space");
  await expect(find).toBeVisible();
  // Looks unlike a note: its own mark, a slanted name and "AI".
  await expect(find.locator(".found-mark")).toHaveText("Pe");
  await expect(find.locator(".ai-mark")).toBeVisible();
  await expect(find.locator(".graph-name")).toHaveCSS("font-style", "italic");

  await page
    .getByRole("button", { name: `${person} mentioned in ${words}, AI's link` })
    .press("Enter");
  const panel = page.getByRole("complementary", { name: "Selected" });
  await expect(panel).toContainText("AI found this.");
  await panel.getByRole("button", { name: "Open the sentence" }).press("Enter");
  await expect(page.getByRole("textbox", { name: "Note text" })).toContainText(
    words,
  );
  expect(page.url()).toContain(`/notes/${note}#paragraph-`);

  // Off again the next time the graph opens.
  await page.goto(`/#explore/${note}`);
  await expect(shown).not.toBeChecked();
  await expect(find).toBeHidden();
});
