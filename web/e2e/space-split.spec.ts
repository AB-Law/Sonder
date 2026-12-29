import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("a shared note is copied into a space as it is kept separate", async ({
  page,
}) => {
  await signIn(page);
  const note = crypto.randomUUID();
  const city = crypto.randomUUID();
  const other = crypto.randomUUID();
  const paragraph = {
    type: "paragraph",
    attrs: { id: crypto.randomUUID() },
    content: [{ type: "text", text: "Jane Jacobs" }],
  };
  const made = await page.request.post("/api/notes", {
    data: {
      note_id: note,
      version_id: crypto.randomUUID(),
      content: { type: "doc", content: [paragraph] },
    },
  });
  expect(made.ok()).toBe(true);
  const spaces = [
    { id: city, name: "Split city", template: "blank" },
    { id: other, name: "Split allotment", template: "blank" },
  ];
  for (const data of spaces) {
    expect((await page.request.post("/api/spaces", { data })).ok()).toBe(true);
    const path = `/api/spaces/${data.id}/notes/${note}`;
    expect((await page.request.put(path)).ok()).toBe(true);
  }

  await page.goto(`/#spaces/${city}`);
  await page.getByRole("button", { name: "Space settings" }).press("Enter");
  await page.getByRole("switch", { name: "Keep separate" }).press("Space");
  await page
    .getByRole("dialog", { name: "Keep this space separate?" })
    .getByRole("button", { name: "Keep separate" })
    .press("Enter");

  const split = page.getByRole("dialog", { name: "Split 1 note first" });
  const choice = split.getByLabel("What happens to Jane Jacobs");
  await expect(choice).toHaveValue("take_out");
  await choice.selectOption("copy");
  await split
    .getByRole("button", { name: "Split and keep separate" })
    .press("Enter");

  await expect(split).toBeHidden();
  await expect(page.getByText("Kept separate", { exact: false })).toBeVisible();
  const inside = await page.request.get(`/api/spaces/${city}/notes`);
  expect(await inside.text()).not.toContain(note);
  const left = await page.request.get(`/api/spaces/${other}/notes`);
  expect(await left.text()).toContain(note);
});
