import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./signIn";

async function createNote(
  page: Page,
  words: string,
  paragraphId: string = crypto.randomUUID(),
): Promise<string> {
  const id = crypto.randomUUID();
  const paragraph = {
    type: "paragraph",
    attrs: { id: paragraphId },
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

test("a note is linked on its map, moved, renamed and unlinked by keyboard", async ({
  page,
}) => {
  await signIn(page);
  const from = await createNote(page, "Why cities forget");
  const to = await createNote(page, "Buried streams");
  await page.goto(`/notes/${from}`);
  await page.getByRole("button", { name: "Map" }).press("Enter");
  const map = page.getByRole("region", { name: "Map of this note" });

  const add = page.getByRole("combobox", { name: "Note to add to the map" });
  await add.fill("Buried str");
  await expect(
    page.getByRole("option", { name: /Buried streams/ }).first(),
  ).toBeVisible();
  await add.press("Enter");
  await expect(map.getByRole("status")).toHaveText("Saved");
  const back = await page.request.get(`/api/notes/${to}/backlinks`);
  expect(await back.text()).toContain(from);

  const box = page.getByRole("button", { name: "Buried streams", exact: true });
  const start = await box.boundingBox();
  await box.press("ArrowRight");
  await expect(map.getByRole("status")).toHaveText("Saved");
  await page.reload();
  await expect(box).toBeVisible();
  expect((await box.boundingBox())?.x).toBeCloseTo((start?.x ?? 0) + 20, 0);

  await page.getByRole("button", { name: /relates to Buried/ }).press("Enter");
  await page
    .getByRole("combobox", { name: "How this note relates to Buried streams" })
    .selectOption("causes");
  await expect(
    page.getByRole("button", { name: /causes Buried/ }),
  ).toBeVisible();

  await page.getByRole("button", { name: "List" }).press("Enter");
  await page
    .getByRole("button", { name: "Why cities forget causes Buried streams" })
    .press("Enter");
  await page
    .getByRole("button", { name: "Remove link to Buried streams" })
    .press("Enter");
  await expect(
    page.getByText("Nothing is linked to or from this note yet."),
  ).toBeVisible();
});

// GRPH-2
test("each link on the map opens its sentence, or says you made it", async ({
  page,
}) => {
  await signIn(page);
  const here = await createNote(page, "Floods of the old town");
  const passage = crypto.randomUUID();
  const source = await createNote(
    page,
    "Nobody remembers. Floods of the old town began here.",
    passage,
  );
  const other = await createNote(page, "Sluice gates");
  for (const link of [
    { from_note_id: source, to_note_id: here, passage_id: passage },
    { from_note_id: here, to_note_id: other },
  ]) {
    const made = await page.request.post("/api/links", {
      data: { link_id: crypto.randomUUID(), ...link },
    });
    expect(made.ok()).toBe(true);
  }
  await page.goto(`/notes/${here}#map`);
  const panel = page.getByRole("region", { name: "Link" });

  await page
    .getByRole("button", { name: /relates to Sluice gates, show source/ })
    .press("Enter");
  await expect(panel).toContainText("You made this link.");
  await expect(panel).toContainText("It has no sentence");
  await panel.press("Escape");

  await page
    .getByRole("button", { name: /to Floods of the old town, show source/ })
    .press("Enter");
  await expect(panel).toContainText("“Floods of the old town began here.”");
  await panel.getByRole("button", { name: "Open the sentence" }).press("Enter");
  await expect(page).toHaveURL(`/notes/${source}#paragraph-${passage}`);
});
