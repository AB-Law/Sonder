import { expect, type Page } from "@playwright/test";

const EMAIL = "sam@example.com";
const PASSWORD = "a short sentence works";

/** The account may exist already: other tests share the database. */
export async function signIn(page: Page) {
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
