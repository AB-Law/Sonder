import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

/* Installing itself is checked by hand (APP-1); this covers what it needs. */
test("Chromium finds nothing that stops the app being installed", async ({
  page,
}) => {
  await page.goto("/");
  const session = await page.context().newCDPSession(page);

  const manifest = await session.send("Page.getAppManifest");
  expect(manifest.url).toContain("/manifest.webmanifest");
  expect(manifest.errors).toEqual([]);
  const { installabilityErrors } = await session.send(
    "Page.getInstallabilityErrors",
  );
  // A test's window is a private one, where nothing can be installed.
  const others = installabilityErrors.filter(
    (error) => error.errorId !== "in-incognito",
  );
  expect(others).toEqual([]);
});

/* APP-2. An installed app opens again at "/", not at the note. */
test("closing the window straight after typing loses no text", async ({
  page,
  context,
}) => {
  await signIn(page);
  await page.getByRole("button", { name: "New note" }).click();
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type("Closed at once.");
  const noteId = page.url().split("/").at(-1) ?? "";
  await page.close();

  const again = await context.newPage();
  await again.goto("/");
  await expect
    .poll(async () => {
      const reply = await again.request.get(`/api/notes/${noteId}`);
      return reply.text();
    })
    .toContain("Closed at once.");
});
