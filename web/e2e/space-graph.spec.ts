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

async function createSpace(page: Page, name: string): Promise<string> {
  const id = crypto.randomUUID();
  const made = await page.request.post("/api/spaces", {
    data: { id, name, template: "story", kept_separate: true },
  });
  expect(made.ok()).toBe(true);
  return id;
}

async function putIn(page: Page, space: string, note: string) {
  const put = await page.request.put(`/api/spaces/${space}/notes/${note}`);
  expect(put.ok()).toBe(true);
}

async function link(page: Page, from: string, to: string) {
  const made = await page.request.post("/api/links", {
    data: {
      link_id: crypto.randomUUID(),
      from_note_id: from,
      to_note_id: to,
      kind: "causes",
    },
  });
  expect(made.ok()).toBe(true);
}

test("GRPH-3: a space's graph shows nothing from another story", async ({
  page,
}) => {
  await signIn(page);
  const stamp = String(Date.now());
  const story = await createSpace(page, `Story A ${stamp}`);
  const other = await createSpace(page, `Story B ${stamp}`);
  const harbour = await createNote(page, `Harbour ${stamp}`);
  const flood = await createNote(page, `Flood ${stamp}`);
  const elsewhere = await createNote(page, `Desert ${stamp}`);
  await putIn(page, story, harbour);
  await putIn(page, story, flood);
  await putIn(page, other, elsewhere);
  await link(page, flood, harbour);

  // Reached by keyboard from the space itself.
  await page.goto(`/#spaces/${story}`);
  await page.getByRole("link", { name: "Graph", exact: true }).press("Enter");

  await expect(page.locator(".graph-dot")).toHaveCount(2);
  await expect(page.getByText(`Desert ${stamp}`)).toHaveCount(0);

  const dot = page.getByRole("button", { name: `Flood ${stamp}, No type` });
  await dot.press("Enter");
  const panel = page.getByRole("complementary", { name: "Selected" });
  await expect(panel).toContainText(`Flood ${stamp}`);
  await page.keyboard.press("Escape");
  await expect(dot).toBeFocused();

  // Another story's name is not found, and the filters work here.
  const box = page.getByRole("searchbox", { name: "Find in this graph" });
  await box.fill(`desert ${stamp}`);
  await box.press("Enter");
  await expect(page.getByText("Nothing here matches.")).toBeVisible();

  await box.fill("");
  await page.getByRole("button", { name: "Filters" }).press("Enter");
  const links = page.getByRole("combobox", { name: "Links" });
  await links.selectOption({ label: "AI’s" });
  await expect(page.locator(".graph-dot")).toHaveCount(0);
  await expect(page.getByText("Nothing here matches.")).toBeVisible();
  await page.getByRole("button", { name: "Clear" }).press("Enter");
  await expect(page.locator(".graph-dot")).toHaveCount(2);

  await page.keyboard.press("l");
  const list = page.getByRole("list", { name: "Notes and links" });
  await expect(list).toContainText(`Harbour ${stamp}`);
  await expect(list).toContainText("causes");
});

test("a space with no notes says so", async ({ page }) => {
  await signIn(page);
  const space = await createSpace(page, `Empty ${String(Date.now())}`);

  await page.goto(`/#spaces/${space}/graph`);

  await expect(page.getByText("Nothing to explore yet")).toBeVisible();
});
