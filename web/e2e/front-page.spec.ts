import { devices, expect, test } from "@playwright/test";

// A phone's size and touch, in the same Chromium as the other tests.
const { viewport, userAgent, deviceScaleFactor, isMobile, hasTouch } =
  devices["Pixel 7"];
test.use({ viewport, userAgent, deviceScaleFactor, isMobile, hasTouch });

test("the front page loads and works on a phone", async ({ page }) => {
  const errors: Error[] = [];
  page.on("pageerror", (error) => errors.push(error));
  await page.goto("/");

  await expect(
    page.getByRole("heading", { level: 1, name: /No thought/ }),
  ).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);

  await page.getByRole("button", { name: /City of water/ }).tap();
  await expect(page.getByText(/Page 41/)).toBeVisible();

  // Another test may already have created the account.
  await page
    .getByRole("banner")
    .getByRole("link", { name: /^(Create account|Sign in)$/ })
    .tap();
  await expect(page.getByLabel("Email")).toBeVisible();

  await page.goBack();
  await expect(
    page.getByRole("heading", { level: 1, name: /No thought/ }),
  ).toBeVisible();
  expect(errors).toEqual([]);
});
