import { expect, test, type Page } from "@playwright/test";

import { chooseOllama, MODEL_REPLY, startOllama } from "./fakeOllama";
import { signIn } from "./signIn";

let ollama: Awaited<ReturnType<typeof startOllama>>;

test.beforeAll(async () => {
  ollama = await startOllama();
});

test.afterAll(() => {
  ollama.stop();
});

async function write(page: Page, ...lines: string[]) {
  await page.goto("/");
  await page.getByRole("button", { name: "New note" }).press("Enter");
  const text = page.getByRole("textbox", { name: "Note text" });
  await expect(text).toBeFocused();
  for (const line of lines) {
    await page.keyboard.type(line);
    await page.keyboard.press("Enter");
  }
  await expect(page.getByRole("status").first()).toHaveText("Saved");
}

async function openAssistant(page: Page) {
  await page.goto("/");
  await page
    .getByRole("navigation", { name: "Main" })
    .getByRole("link", { name: "Assistant" })
    .press("Enter");
  await expect(
    page.getByRole("textbox", { name: "Your question" }),
  ).toBeFocused();
}

async function ask(page: Page, question: string) {
  // Nothing can be sent until the screen knows who will answer.
  await expect(page.getByLabel("Answer with")).toBeVisible();
  await page.getByRole("textbox", { name: "Your question" }).fill(question);
  await page.keyboard.press("Enter");
}

test("a quote opens its paragraph, and Back returns to it, by keyboard", async ({
  page,
}) => {
  await signIn(page);
  await chooseOllama(page);
  const word = `lantern${String(Date.now())}`;
  const sentence = `The harbour light was a ${word}`;
  await write(page, "Night walk", "We set out late.", sentence);
  await openAssistant(page);
  // ASST-12: who will answer shows before anything is sent.
  await expect(page.getByText(/Stays on this computer \(.+\)/)).toBeVisible();
  await expect(page.getByLabel("Answer with")).toHaveValue("local");

  await ask(page, `What did I write about the ${word}?`);
  await expect(page.getByText(MODEL_REPLY)).toBeVisible();
  const quoted = page.getByRole("link", { name: "Night walk" });
  await expect(page.getByText(`“${sentence}”`)).toBeVisible();

  // ASST-11: the note opens at that paragraph.
  await quoted.press("Enter");
  await expect(page.locator(".note-found")).toHaveText(sentence);
  await page.getByRole("button", { name: "Back to the answer" }).press("Enter");
  await expect(quoted).toBeFocused();
});

test("another world starts a conversation with nothing from the old one", async ({
  page,
}) => {
  await signIn(page);
  await chooseOllama(page);
  const world = `Glass ${String(Date.now())}`;
  const made = await page.request.post("/api/spaces", {
    data: {
      id: crypto.randomUUID(),
      name: world,
      template: "blank",
      keep_separate: true,
    },
  });
  expect(made.ok()).toBe(true);
  const word = `otter${String(Date.now())}`;
  await write(page, "River", `I saw an ${word}`);
  await openAssistant(page);
  await ask(page, `Where is the ${word}?`);
  await expect(page.getByText(MODEL_REPLY)).toBeVisible();

  // ASST-17.
  await page.getByLabel("Ask about").selectOption(`${world} (separate)`);
  await expect(page.getByText(/This is a new conversation/)).toBeVisible();
  await expect(page.getByText(MODEL_REPLY)).toBeHidden();
  await ask(page, `Where is the ${word}?`);
  await expect(page.getByText("Found nothing")).toBeVisible();

  await page.getByLabel("Ask about").selectOption("Real life");
  await ask(page, `And now the ${word}?`);
  await expect(page.getByText(MODEL_REPLY)).toBeVisible();
  expect(ollama.received.at(-1)).toMatchObject({ earlier: [] });
});
