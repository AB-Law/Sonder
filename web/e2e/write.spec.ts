import { expect, test, type Page } from "@playwright/test";

const EMAIL = "sam@example.com";
const PASSWORD = "a short sentence works";

/** The account may exist already: other tests share the database. */
async function signIn(page: Page) {
  const account = { name: "Sam", email: EMAIL, password: PASSWORD };
  const register = await page.request.post("/api/auth/register", {
    data: account,
  });
  if (!register.ok()) {
    const signedIn = await page.request.post("/api/auth/sign-in", {
      data: { email: EMAIL, password: PASSWORD },
    });
    expect(signedIn.ok()).toBe(true);
  }
  await page.goto("/");
}

/*
 * SAVE-1 and SAVE-5. The test API has no AI provider at all, so saving here is
 * saving with every provider off.
 */
test("what is typed by keyboard is there after a reload", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();

  await page.keyboard.type("Rivers");
  await page.keyboard.press("Enter");
  await page.keyboard.type("Most cities hid them.");
  await page.keyboard.press("Enter");
  await page.keyboard.type("## Old maps");
  await page.keyboard.press("Enter");
  await page.keyboard.type("> Is forgetting a choice?");
  await page.keyboard.press("Enter");
  await page.keyboard.press("Enter");
  await page.keyboard.type("- Walk the canal");
  await page.keyboard.press("Enter");
  await page.keyboard.type("Find the survey");
  await expect(page.getByRole("status")).toHaveText("Saved");

  await page.reload();

  await expect(text.locator("h1")).toHaveText("Rivers");
  await expect(text.locator("h2")).toHaveText("Old maps");
  await expect(text.locator("blockquote")).toHaveText(
    "Is forgetting a choice?",
  );
  await expect(text.locator("li")).toHaveText([
    "Walk the canal",
    "Find the survey",
  ]);

  // Splitting a stored paragraph must give the two halves their own IDs.
  await text.getByText("Most cities hid them.").click();
  await page.keyboard.press("End");
  for (const key of Array<string>("them.".length).fill("ArrowLeft")) {
    await page.keyboard.press(key);
  }
  await page.keyboard.press("Enter");
  await expect(page.getByRole("status")).toHaveText("Saved");
  await page.reload();
  await expect(text).toContainText("them.");

  await page.getByRole("button", { name: "← Home" }).click();
  await page.getByRole("button", { name: "Continue your last note" }).click();
  await expect(text.locator("h1")).toHaveText("Rivers");
});
