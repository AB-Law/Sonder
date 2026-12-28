import { expect, test, type BrowserContext, type Page } from "@playwright/test";

import { signIn } from "./signIn";

/* SAVE-4. "Offline" is the API not answering, as in offline.spec.ts. */
const api = (url: URL) => url.pathname.startsWith("/api/");

async function device(browser: {
  newContext: () => Promise<BrowserContext>;
}): Promise<[BrowserContext, Page]> {
  const context = await browser.newContext();
  const page = await context.newPage();
  await signIn(page);
  return [context, page];
}

async function writeOffline(context: BrowserContext, page: Page, line: string) {
  await context.route(api, (route) => route.abort());
  await page.getByRole("textbox", { name: "Note text" }).click();
  await page.keyboard.press("Control+End");
  await page.keyboard.press("Enter");
  await page.keyboard.type(line);
  await expect(page.getByRole("status")).toHaveText("Saved on this device");
}

test("two devices written offline keep both and ask which", async ({
  browser,
}) => {
  const [laptopContext, laptop] = await device(browser);
  await laptop.getByRole("button", { name: "New note" }).click();
  const first = laptop.getByRole("textbox", { name: "Note text" });
  await expect(first).toBeFocused();
  await laptop.keyboard.type("Rivers");
  await expect(laptop.getByRole("status")).toHaveText("Saved");
  const address = laptop.url();

  const [phoneContext, phone] = await device(browser);
  await phone.goto(address);
  await expect(phone.getByRole("textbox", { name: "Note text" })).toContainText(
    "Rivers",
  );

  await writeOffline(laptopContext, laptop, "From the laptop.");
  await writeOffline(phoneContext, phone, "From the phone.");
  await laptopContext.unroute(api);
  await expect(laptop.getByRole("status")).toHaveText("Saved");
  await phoneContext.unroute(api);
  await expect(phone.getByRole("status")).toHaveText("Saved");

  await phone
    .getByRole("button", { name: "Choose which to keep" })
    .press("Enter");
  const newest = phone.getByRole("region", { name: "Saved last" });
  const other = phone.getByRole("region", { name: "The other one" });
  await expect(newest).toContainText("From the phone.");
  await expect(other).toContainText("From the laptop.");

  await other.getByRole("button", { name: "Keep this one" }).press("Enter");
  await expect(phone.getByText("Kept the other version")).toBeVisible();
  await phone.getByRole("button", { name: "Open the note" }).click();
  const text = phone.getByRole("textbox", { name: "Note text" });
  await expect(text).toContainText("From the laptop.");
  await expect(text).not.toContainText("From the phone.");

  await phone.getByRole("button", { name: "History" }).click();
  await expect(
    phone.getByRole("button", { name: "Restore this version" }),
  ).toBeVisible();
  await laptopContext.close();
  await phoneContext.close();
});
