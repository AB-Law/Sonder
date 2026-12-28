import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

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

test("a note's map is moved, renamed and unlinked by keyboard", async ({
  page,
}) => {
  await signIn(page);
  const from = await createNote(page, "Why cities forget");
  const to = await createNote(page, "Buried streams");
  const linked = await page.request.post("/api/links", {
    data: { link_id: crypto.randomUUID(), from_note_id: from, to_note_id: to },
  });
  expect(linked.ok()).toBe(true);
  await page.goto(`/notes/${from}#map`);

  const box = page.getByRole("button", { name: "Buried streams", exact: true });
  const start = await box.boundingBox();
  await box.press("ArrowRight");
  await expect(page.getByRole("status")).toHaveText("Saved");
  await page.reload();
  await expect(box).toBeVisible();
  expect((await box.boundingBox())?.x).toBeCloseTo((start?.x ?? 0) + 20, 0);

  await page.getByRole("button", { name: /relates to Buried/ }).press("Enter");
  await page.getByRole("combobox").selectOption("causes");
  await expect(
    page.getByRole("button", { name: /causes Buried/ }),
  ).toBeVisible();

  await page.getByRole("button", { name: "List" }).press("Enter");
  await page
    .getByRole("button", { name: "Remove link to Buried streams" })
    .press("Enter");
  await expect(page.getByText("This note links to nothing yet.")).toBeVisible();
});
