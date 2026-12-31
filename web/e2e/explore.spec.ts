import { execFileSync } from "node:child_process";

import { expect, test, type Locator, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/** Links made-up notes to a note, or takes them away: see e2e_links.py. */
function neighbours(command: "fill" | "clear", note: string, count = 0) {
  execFileSync(
    "uv",
    [
      "run",
      "--frozen",
      "python",
      "-m",
      "tests.e2e_links",
      command,
      note,
      String(count),
    ],
    { cwd: "../server" },
  );
}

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

/**
 * Gives the note a type, making the type if the account has none so named.
 * Other tests make their own types, so these names must be no other test's.
 */
async function giveType(page: Page, note: string, name: string) {
  await page.request.post("/api/note-types", {
    data: { type_id: crypto.randomUUID(), name },
  });
  const types = await page.request.get("/api/note-types");
  const all: unknown = await types.json();
  const set = await page.request.put(`/api/notes/${note}/type`, {
    data: { type_id: idNamed(all, name) },
  });
  expect(set.ok()).toBe(true);
}

/** The ID of the item with this name in a list the API answered. */
function idNamed(all: unknown, name: string): unknown {
  const items: unknown[] = Array.isArray(all) ? all : [];
  for (const item of items) {
    if (typeof item === "object" && item && "name" in item && "id" in item) {
      if (item.name === name) {
        return item.id;
      }
    }
  }
  return null;
}

async function listSaysTheSame(page: Page, panel: Locator, letters: string[]) {
  // The list says the same.
  await page.keyboard.press("l");
  const list = page.getByRole("list", { name: "Notes and links" });
  await expect(list).toContainText("Theory");
  await expect(list).toContainText("Atlas");
  await expect(list.locator(".type-mark")).toContainText(letters);
  await expect(list).toContainText("AI causes");
  await expect(list).toContainText("· yours");
  await list
    .getByRole("button", { name: /your link/ })
    .first()
    .press("Enter");
  await expect(panel).toContainText("You made this link.");
}

/**
 * A Theory with three links: yours from a sentence, yours to an Atlas, and one
 * made as AI's.
 */
async function threeLinks(page: Page) {
  const stamp = String(Date.now());
  const words = `The walk ${stamp} is why cities forget.`;
  const middle = await createNote(page, `Rivers ${stamp}`);
  const paragraph = crypto.randomUUID();
  const written = await createNote(page, words, paragraph);
  // A link with the sentence it came from, as typing @ makes it.
  const inText = await page.request.post("/api/links", {
    data: {
      link_id: crypto.randomUUID(),
      from_note_id: written,
      to_note_id: middle,
      passage_id: paragraph,
      kind: "causes",
    },
  });
  expect(inText.ok()).toBe(true);
  const plain = await createNote(page, `Old map ${stamp}`);
  await link(page, middle, plain);
  await giveType(page, middle, "Theory");
  await giveType(page, plain, "Atlas");
  neighbours("fill", middle, 1);

  return { stamp, words, middle, written };
}

test("GRPH-2, 4 and 5: links and types are told apart and opened", async ({
  page,
}) => {
  await signIn(page);
  await page.emulateMedia({ forcedColors: "active", reducedMotion: "reduce" });
  const { stamp, words, middle, written } = await threeLinks(page);

  await page.goto(`/notes/${middle}`);
  await page.getByRole("button", { name: "Explore" }).press("Enter");

  // Told apart by letters and shape, not colour.
  const marks = page.locator(".graph-dot .type-mark");
  await expect(marks).toHaveCount(4);
  const idea = page.getByRole("button", { name: `Rivers ${stamp}, Theory` });
  const book = page.getByRole("button", { name: `Old map ${stamp}, Atlas` });
  // Which letters depends on the account's other types, so only that each has
  // its own is checked.
  const letters = (dot: typeof idea) => dot.locator(".type-mark").innerText();
  const theory = await letters(idea);
  const atlas = await letters(book);
  expect(theory).toMatch(/^\p{L}{1,3}$/u);
  expect(atlas).toMatch(/^\p{L}{1,3}$/u);
  expect(theory).not.toBe(atlas);
  const shape = (dot: typeof idea) =>
    dot.locator(".type-mark").getAttribute("class");
  expect(await shape(idea)).not.toBe(await shape(book));

  const yours = page.getByRole("button", {
    name: `${words} causes Rivers ${stamp}, your link`,
  });
  const ai = page.getByRole("button", {
    name: `Made-up neighbour 0 causes Rivers ${stamp}, AI's link`,
  });
  await expect(yours).toHaveText("causes");
  await expect(ai).toHaveText("AI causes");

  // The arrow keys go from dot to dot.
  await idea.focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.locator(".graph-dot:focus")).toHaveCount(1);
  await expect(idea).not.toBeFocused();

  const panel = page.getByRole("complementary", { name: "Selected" });
  await ai.press("Enter");
  await expect(panel).toContainText("AI made this link.");
  await expect(panel).toContainText("It has no sentence");
  await page.keyboard.press("Escape");
  await expect(ai).toBeFocused();

  await listSaysTheSame(page, panel, [theory, atlas]);

  await page.getByRole("button", { name: "List" }).press("Enter");
  await yours.press("Enter");
  await panel.getByRole("button", { name: "Open the sentence" }).press("Enter");
  await expect(page.getByRole("textbox", { name: "Note text" })).toContainText(
    words,
  );
  expect(page.url()).toContain(`/notes/${written}#paragraph-`);
  neighbours("clear", middle);
});

test("GRPH-1: 3,000 links show at most 500 notes, with more to see", async ({
  page,
}) => {
  await signIn(page);
  const middle = await createNote(page, `Crowded ${String(Date.now())}`);
  neighbours("fill", middle, 3000);
  try {
    await page.goto(`/#explore/${middle}`);

    // The middle note is one of the 500.
    await expect(page.locator(".graph-dot")).toHaveCount(500);
    await expect(page.getByText(/Showing 499 of 3000/)).toBeVisible();
    await page.getByRole("button", { name: "Show the next ones" }).click();
    await expect(
      page.getByRole("button", { name: "Back to the closest" }),
    ).toBeVisible();
    await expect(page.locator(".graph-dot")).toHaveCount(500);
  } finally {
    neighbours("clear", middle);
  }
});

test("GRPH-6: search and filters work by keyboard", async ({ page }) => {
  await signIn(page);
  const stamp = String(Date.now());
  const middle = await createNote(page, `Delta ${stamp}`);
  neighbours("fill", middle, 600);
  try {
    const heron = await createNote(page, `Heron ${stamp}`);
    await link(page, middle, heron);
    await giveType(page, heron, "Wader");
    await page.goto(`/#explore/${middle}`);
    await expect(page.locator(".graph-dot")).toHaveCount(500);

    // One link, so it is past the first 500 whichever way its ID sorts.
    const box = page.getByRole("searchbox", { name: "Find in this graph" });
    await box.fill(`heron ${stamp}`);
    await box.press("Enter");
    const dot = page.getByRole("button", { name: `Heron ${stamp}, Wader` });
    await expect(dot).toBeFocused();

    await page.getByRole("button", { name: "Filters" }).press("Enter");
    const type = page.getByRole("combobox", { name: "Type" });
    await type.focus();
    await type.selectOption({ label: "Wader" });
    await expect(page.locator(".graph-dot")).toHaveCount(2);
    await expect(type).toBeFocused();

    const links = page.getByRole("combobox", { name: "Links" });
    await links.selectOption({ label: "AI’s" });
    await expect(page.locator(".graph-dot")).toHaveCount(1);
    await expect(page.getByText("Nothing here matches.")).toBeVisible();

    await page.getByRole("button", { name: "Clear" }).press("Enter");
    await expect(page.locator(".graph-dot")).toHaveCount(500);
  } finally {
    neighbours("clear", middle);
  }
});
