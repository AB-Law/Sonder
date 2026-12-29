import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("from a story, @ offers a real note only as based on", async ({
  page,
}) => {
  await signIn(page);
  const name = `Ashoka ${String(Date.now())}`;
  const real = crypto.randomUUID();
  const inside = crypto.randomUUID();
  const space = crypto.randomUUID();

  const write = async (note: string, words: string) => {
    const paragraph = {
      type: "paragraph",
      attrs: { id: crypto.randomUUID() },
      content: [{ type: "text", text: words }],
    };
    const made = await page.request.post("/api/notes", {
      data: {
        note_id: note,
        version_id: crypto.randomUUID(),
        content: { type: "doc", content: [paragraph] },
      },
    });
    expect(made.ok()).toBe(true);
  };
  await write(real, name);
  await write(inside, "A scene");
  const story = { id: space, name: "Old kings", template: "story" };
  await page.request.post("/api/spaces", { data: story });
  await page.request.put(`/api/spaces/${space}/notes/${inside}`);

  await page.goto(`/notes/${inside}`);
  const text = page.getByRole("textbox", { name: "Note text" });
  await text.press("Control+End");
  await page.keyboard.type(` @${name}`);
  await page.getByRole("option", { name: /Based on/ }).click();
  await expect(text.getByRole("link", { name })).toBeVisible();

  await expect
    .poll(async () => {
      const reply = await page.request.get(`/api/notes/${inside}/links`);
      return reply.text();
    })
    .toContain('"based_on"');
});
