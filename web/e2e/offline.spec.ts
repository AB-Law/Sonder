import { expect, test, type BrowserContext, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/*
 * SAVE-2. "Offline" is the API not answering: the web app itself still loads,
 * as it does from its own program on the same computer.
 */
/** The API's own path: the app's code has folders called api too. */
const api = (url: URL) => url.pathname.startsWith("/api/");

async function goOffline(context: BrowserContext) {
  await context.route(api, (route) => route.abort());
}

/** The newest version the server has of the note, with its number. */
async function stored(page: Page, noteId: string) {
  const reply = await page.request.get(`/api/notes/${noteId}`);
  const body: unknown = await reply.json();
  return JSON.stringify(body);
}

test("text written offline survives closing and is sent once", async ({
  browser,
}) => {
  const first = await browser.newContext();
  const page = await first.newPage();
  await signIn(page);
  await page.getByRole("button", { name: "New note" }).click();
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  await page.keyboard.type("Rivers");
  await expect(page.getByRole("status")).toHaveText("Saved");
  const address = page.url();
  const noteId = address.split("/").at(-1) ?? "";

  await goOffline(first);
  await page.keyboard.press("Enter");
  await page.keyboard.type("Written with no connection.");
  await expect(page.getByRole("status")).toHaveText("Saved on this device");

  // Closing the browser keeps its cookies and storage, and nothing else.
  const kept = await first.storageState();
  await first.close();
  const second = await browser.newContext({ storageState: kept });
  await goOffline(second);
  const reopened = await second.newPage();
  await reopened.goto(address);
  await second.unroute(api);

  const again = reopened.getByRole("textbox", { name: "Note text" });
  await expect(again).toContainText("Written with no connection.");
  await expect
    .poll(() => stored(reopened, noteId))
    .toContain("Written with no connection.");
  expect(await stored(reopened, noteId)).toContain('"number":2');
  await second.close();
});
