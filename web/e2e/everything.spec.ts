import { execFileSync } from "node:child_process";

import { expect, test, type Page } from "@playwright/test";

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

test("GRPH-1: everything opens by keyboard, at most 500 nodes at once", async ({
  page,
}) => {
  await signIn(page);
  await page.emulateMedia({ reducedMotion: "reduce" });
  const stamp = String(Date.now());
  const hub = await createNote(page, `Hub ${stamp}`);
  neighbours("fill", hub, 5000);
  try {
    await page.goto("/");
    await page
      .getByRole("navigation", { name: "Main" })
      .getByRole("link", { name: "Explore" })
      .press("Enter");

    const group = page.getByRole("button", {
      name: `Hub ${stamp}, 5001 notes`,
    });
    await group.press("Enter");
    await expect(
      page.getByText("Showing 400 of 5001 notes in this group"),
    ).toBeVisible();
    await expect(
      page.getByRole("button", { name: `Hub ${stamp}, No type` }),
    ).toBeFocused();
    expect(await page.locator(".graph-dot").count()).toBeLessThanOrEqual(500);

    await page
      .getByRole("button", { name: "Show the next ones" })
      .press("Enter");
    await expect(
      page.getByRole("button", { name: "Back to the best linked" }),
    ).toBeVisible();
    expect(await page.locator(".graph-dot").count()).toBeLessThanOrEqual(500);

    await page.getByRole("button", { name: "Close group" }).press("Enter");
    await expect(group).toBeFocused();
  } finally {
    neighbours("clear", hub);
  }
});

test("search opens a group, filters narrow it, and the list has it", async ({
  page,
}) => {
  await signIn(page);
  const stamp = String(Date.now());
  const first = await createNote(page, `Estuary ${stamp}`);
  const second = await createNote(page, `Sandbank ${stamp}`);
  const third = await createNote(page, `Lighthouse ${stamp}`);
  await link(page, first, second);
  await link(page, first, third);
  await page.goto("/#explore");

  const box = page.getByRole("searchbox", { name: "Find in this graph" });
  await box.fill(`lighthouse ${stamp}`);
  await box.press("Enter");
  const found = page.getByRole("button", {
    name: `Lighthouse ${stamp}, No type`,
  });
  await expect(found).toBeFocused();

  await page.getByRole("button", { name: "Filters" }).press("Enter");
  await page.getByRole("combobox", { name: "Links" }).selectOption({
    label: "AI’s",
  });
  await expect(found).toHaveCount(0);
  await page.getByRole("button", { name: "Clear" }).press("Enter");
  await expect(found).toBeVisible();

  await page.getByRole("button", { name: "List" }).press("Enter");
  await expect(
    page.getByRole("list", { name: "Notes and links" }),
  ).toContainText(`Sandbank ${stamp}`);
});
