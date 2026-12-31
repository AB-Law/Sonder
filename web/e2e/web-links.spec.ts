import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("a pasted web address is still a link after a reload", async ({
  page,
  context,
}) => {
  // Sonder never fetches the page, and the test must not reach the internet.
  await context.route("https://example.com/**", (route) =>
    route.fulfill({ contentType: "text/html", body: "<h1>Elsewhere</h1>" }),
  );
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await signIn(page);
  const text = page.getByRole("textbox", { name: "Note text" });
  const address = `https://example.com/${String(Date.now())}`;

  await page.getByRole("button", { name: "New note" }).press("Enter");
  await expect(text).toBeFocused();
  await page.keyboard.type("Reading");
  await page.keyboard.press("Enter");
  await page.evaluate((value) => navigator.clipboard.writeText(value), address);
  await page.keyboard.press("Control+v");
  const link = text.getByRole("link", { name: address });
  await expect(link).toBeVisible();
  await expect(page.getByRole("status")).toHaveText("Saved");

  await page.reload();
  const clicked = context.waitForEvent("page");
  await link.click();
  const tab = await clicked;
  await expect(tab).toHaveURL(address);
  expect(await tab.evaluate(() => window.opener === null)).toBe(true);
  await tab.close();

  // Alt and Enter open it too, from the keyboard.
  await text.focus();
  // The last line is empty, so the link is one line up.
  await page.keyboard.press("Control+End");
  await page.keyboard.press("ArrowUp");
  const keyed = context.waitForEvent("page");
  await page.keyboard.press("Alt+Enter");
  await expect(await keyed).toHaveURL(address);
});
