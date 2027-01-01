import { execFileSync } from "node:child_process";

import { expect, test } from "@playwright/test";

import { signIn } from "./signIn";

/** The real worker, with a pretend model: see server/tests/journeys. */
function runWorker() {
  execFileSync(
    "uv",
    ["run", "--frozen", "python", "-m", "tests.journeys.browser_worker"],
    { cwd: "../server", timeout: 60_000 },
  );
}

/** A zip of one good note and one file that is not text. */
function zipWithOneBadFile(title: string): Buffer {
  const script = [
    "import io, sys, zipfile",
    "made = io.BytesIO()",
    "with zipfile.ZipFile(made, 'w') as zipped:",
    "    zipped.writestr(f'notes/{sys.argv[1]}.md', f'# {sys.argv[1]}\\n[Words](gone.md).')",
    "    zipped.writestr('notes/broken.md', bytes([255, 254, 0, 1]))",
    "sys.stdout.buffer.write(made.getvalue())",
  ].join("\n");
  return execFileSync("python3", ["-c", script, title]);
}

test("IMP-6: a zip with one bad file, by keyboard, names it", async ({
  page,
}) => {
  await signIn(page);
  const title = `Imported ${String(Date.now())}`;
  await page.getByRole("link", { name: "Library" }).press("Enter");
  await page.getByRole("link", { name: "Import", exact: true }).press("Enter");

  const chooser = page.waitForEvent("filechooser");
  await page.getByRole("button", { name: "Choose a file" }).press("Enter");
  await (
    await chooser
  ).setFiles({
    name: "my-notes.zip",
    mimeType: "application/zip",
    buffer: zipWithOneBadFile(title),
  });
  await page.getByRole("button", { name: "Import" }).press("Enter");
  await expect(page.getByText("Read 0 of 2 files")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Importing" })).toBeFocused();

  runWorker();

  await expect(
    page.getByRole("heading", { name: "Imported, with problems" }),
  ).toBeVisible();
  await expect(page.getByText("notes/broken.md")).toBeVisible();
  await expect(
    page.getByText("The link to “gone.md” found no file. It stays as words."),
  ).toBeVisible();

  // The result stays when you come back.
  await page.getByRole("link", { name: "Notes" }).press("Enter");
  await expect(page.getByRole("list", { name: "Notes" })).toContainText(title);
  await page.getByRole("link", { name: "Import", exact: true }).press("Enter");
  await expect(page.getByText("notes/broken.md")).toBeVisible();
});

/** One page with these words, made by the server's test helper. */
function pdfOf(words: string): Buffer {
  const script =
    "import sys; from tests.library.pdfs import pdf; sys.stdout.buffer.write(pdf(sys.argv[1]))";
  return execFileSync(
    "uv",
    ["run", "--frozen", "python", "-c", script, words],
    {
      cwd: "../server",
    },
  );
}

test("a PDF becomes a note, and the file opens from it", async ({ page }) => {
  await signIn(page);
  const title = `Study ${String(Date.now())}`;
  await page.goto("/#library/import");
  const another = page.getByRole("button", { name: "Import another file" });
  const first = page.getByRole("button", { name: "Choose a file" });
  await expect(another.or(first)).toBeVisible();
  if (await another.isVisible()) {
    await another.click();
  }

  const chooser = page.waitForEvent("filechooser");
  await first.click();
  await (
    await chooser
  ).setFiles({
    name: `${title}.pdf`,
    mimeType: "application/pdf",
    buffer: pdfOf(title),
  });
  await page.getByRole("button", { name: "Import" }).click();

  await expect(page.getByRole("heading", { name: "Imported" })).toBeVisible();
  await page.getByRole("link", { name: title, exact: true }).click();
  await expect(page.getByRole("textbox", { name: "Note text" })).toContainText(
    title,
  );
  const details = page.getByRole("complementary", { name: "Details" });
  const link = details.getByRole("link", { name: `${title}.pdf` });
  await expect(link).toBeVisible();
  const file = await page.request.get((await link.getAttribute("href")) ?? "");
  expect(file.headers()["content-type"]).toBe("application/pdf");
});
