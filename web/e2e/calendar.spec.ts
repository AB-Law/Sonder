import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

test("an entry planned on a day ahead shows in its week and month", async ({
  page,
}) => {
  await signIn(page);
  await page.goto("/today/2031-03-12");
  await page.getByRole("button", { name: "Schedule: Off" }).click();
  await expect(page.getByText("The journal opens on the day.")).toBeVisible();

  const schedule = page.getByRole("complementary", { name: "Schedule" });
  await schedule.getByRole("button", { name: /^Add to/ }).press("Enter");
  const form = page.getByRole("dialog", { name: "New entry" });
  await form.getByLabel("Title").fill("Writing group");
  await form.getByLabel("From").fill("18:00");
  await form.getByLabel("To").fill("20:00");
  await form.getByRole("button", { name: "Save" }).press("Enter");
  const entry = page.getByRole("button", {
    name: "Writing group, 18:00 to 20:00",
  });
  await expect(entry).toBeVisible();

  await page.getByRole("button", { name: "Week", exact: true }).click();
  await expect(entry).toBeVisible();
  await page.getByRole("button", { name: "Month", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Wednesday 12 March, 1 entry" }),
  ).toBeVisible();

  await page.reload();
  await page.getByRole("button", { name: /12 March/ }).click();
  await entry.click();
  await page.getByRole("button", { name: "Delete entry" }).click();
  await expect(entry).toHaveCount(0);
  // The other tests expect it off, as it starts.
  await page.getByRole("button", { name: "Schedule: On" }).click();
  await expect(schedule).toHaveCount(0);
});
