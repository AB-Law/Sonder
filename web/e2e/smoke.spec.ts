import { expect, test } from "@playwright/test";

test("the app opens", async ({ page }) => {
  const errors: Error[] = [];
  page.on("pageerror", (error) => errors.push(error));

  await page.goto("/");

  await expect(page).toHaveTitle(/Sonder/);
  await expect(
    page.getByRole("banner").getByText("Sonder", { exact: true }),
  ).toBeVisible();
  expect(errors).toEqual([]);
});

test("the app's address reaches the API", async ({ request }) => {
  const response = await request.get("/api/health");

  expect(await response.json()).toEqual({ status: "ok" });
});
