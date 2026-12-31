import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi, type Sent } from "../../test/fakeApi";
import { AssistantScreen } from "./AssistantScreen";
import { clearConversation } from "./conversation";

const WORLD = "33333333-3333-4333-8333-333333333333";
const LOCAL = { model: "llama3" };
const CLOUD = { model: "claude-haiku-5-5", company: "anthropic" };
const POINT = {
  says: "You want the work to be found.",
  quote: "I want someone to find the work.",
  note_id: "11111111-1111-4111-8111-111111111111",
  paragraph_id: "22222222-2222-4222-8222-222222222222",
  note_name: "Why I keep the notebooks",
  journal_day: null,
  edited_at: "2026-03-12T10:00:00Z",
  private: true,
};

// jsdom has the element but not this method.
Element.prototype.scrollIntoView = () => undefined;

afterEach(() => {
  cleanup();
  clearConversation();
  window.history.replaceState(null, "", "/");
});

function ok(body: unknown) {
  return { status: 200, body };
}

function models(local: unknown = LOCAL, cloud: unknown = CLOUD) {
  return ok({ local, cloud, default: local ? "local" : "cloud" });
}

function reply(changes: object = {}) {
  const base = { outcome: "answered", place: "local", points: [POINT] };
  return ok({ ...base, turn_id: "t1", ...changes });
}

function refused(reason: string) {
  return { status: 409, body: { reason, detail: `Because ${reason}.` } };
}

type Answers = Parameters<typeof fakeApi>[0];

function open(changes: Answers = {}) {
  const answers: Answers = {
    "/assistant/models": models(),
    "/assistant/ask": reply(),
    "/spaces": ok([
      { id: WORLD, name: "The Glass River", kept_separate: true },
      { id: "s2", name: "Cooking", kept_separate: false },
    ]),
    ...changes,
  };
  const sent = fakeApi(answers);
  const screen = render(<AssistantScreen />);
  return { sent, answers, screen };
}

const box = () => screen.getByLabelText("Your question");

async function ask(question: string) {
  await screen.findByLabelText("Answer with");
  fireEvent.change(box(), { target: { value: question } });
  fireEvent.keyDown(box(), { key: "Enter" });
}

function questions(sent: Sent[]): unknown[] {
  return sent
    .filter(({ path }) => path === "/assistant/ask")
    .map(({ body }): unknown => JSON.parse(body));
}

test("who will answer is said before anything is sent", async () => {
  const { sent } = open();

  expect(
    await screen.findByText(/Stays on this computer \(llama3\)/),
  ).toBeDefined();
  fireEvent.change(screen.getByLabelText("Answer with"), {
    target: { value: "cloud" },
  });

  expect(
    screen.getByText(/goes to Anthropic \(claude-haiku-5-5\)/),
  ).toBeDefined();
  expect(questions(sent)).toEqual([]);
});

test("an answer quotes your words and links to the paragraph", async () => {
  open();
  await ask("What about ambition?");

  const link = await screen.findByRole("link", { name: POINT.note_name });
  expect(link.getAttribute("href")).toBe(
    `/notes/${POINT.note_id}#paragraph-${POINT.paragraph_id}`,
  );
  expect(screen.getByText(`“${POINT.quote}”`)).toBeDefined();
  expect(screen.getByText(/private/, { selector: "figcaption" })).toBeDefined();
});

test("a follow-up sends the last turn, and another world sends nothing", async () => {
  const { sent } = open();
  await ask("First?");
  await screen.findByRole("link", { name: POINT.note_name });
  await ask("Second?");
  await waitFor(() => {
    expect(questions(sent)).toHaveLength(2);
  });
  expect(questions(sent)[1]).toMatchObject({ follows: "t1" });

  fireEvent.change(screen.getByLabelText("Ask about"), {
    target: { value: WORLD },
  });
  expect(screen.queryByText("First?")).toBeNull();
  expect(screen.getByText(/This is a new conversation/)).toBeDefined();
  await ask("Third?");

  await waitFor(() => {
    expect(questions(sent)).toHaveLength(3);
  });
  expect(questions(sent)[2]).toEqual({
    question: "Third?",
    place: "local",
    follows: null,
    world_id: WORLD,
  });
});

test("only separate spaces are worlds of their own", async () => {
  open();
  await screen.findByRole("option", { name: "The Glass River (separate)" });

  expect(screen.queryByRole("option", { name: /Cooking/ })).toBeNull();
});

test("it can be stopped, and asked again", async () => {
  const { sent, answers } = open({ "/assistant/ask": "never" });
  await ask("Slow?");
  expect(screen.getByText(/Reading your notes/)).toBeDefined();

  fireEvent.click(screen.getByRole("button", { name: "Stop" }));
  expect(screen.getByText(/You stopped this answer/)).toBeDefined();

  answers["/assistant/ask"] = reply();
  fireEvent.click(screen.getByRole("button", { name: "Ask again" }));
  await screen.findByRole("link", { name: POINT.note_name });
  expect(questions(sent)).toHaveLength(2);
});

test.each([
  [{ outcome: "found_nothing", points: [] }, "Found nothing"],
  [
    { outcome: "cannot_answer_fully", points: [] },
    "This version can’t answer that fully",
  ],
  [{ left_out: 3 }, /3 private paragraphs were left out/],
  [{ words_only: true }, /found by their words only/],
])("it says what came of it: %o", async (changes, words) => {
  open({ "/assistant/ask": reply(changes) });
  await ask("Anything?");

  expect(await screen.findByText(words)).toBeDefined();
});

test("a failed answer can be tried again", async () => {
  const { answers } = open({ "/assistant/ask": "down" });
  await ask("Anything?");
  await screen.findByText("No answer this time");

  answers["/assistant/ask"] = reply();
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  await screen.findByRole("link", { name: POINT.note_name });
});

test("private earlier answers can be followed up on this computer", async () => {
  const { sent, answers } = open();
  await ask("First?");
  await screen.findByRole("link", { name: POINT.note_name });
  answers["/assistant/ask"] = refused("private_earlier");
  fireEvent.change(screen.getByLabelText("Answer with"), {
    target: { value: "cloud" },
  });
  await ask("Second?");
  await screen.findByText("Because private_earlier.");

  answers["/assistant/ask"] = reply();
  fireEvent.click(
    await screen.findByRole("button", { name: "Ask on this computer" }),
  );

  await waitFor(() => {
    expect(questions(sent)).toHaveLength(3);
  });
  expect(questions(sent)[2]).toMatchObject({ place: "local", follows: "t1" });
});

test("a conversation that cannot go on is started again", async () => {
  const { sent, answers } = open();
  await ask("First?");
  await screen.findByRole("link", { name: POINT.note_name });
  answers["/assistant/ask"] = refused("new_conversation");
  await ask("Second?");
  await screen.findByText("Because new_conversation.");

  answers["/assistant/ask"] = reply();
  fireEvent.click(
    await screen.findByRole("button", { name: "Ask in a new conversation" }),
  );

  await waitFor(() => {
    expect(questions(sent)).toHaveLength(3);
  });
  expect(questions(sent)[2]).toMatchObject({ follows: null });
  expect(screen.queryByText("First?")).toBeNull();
});

test("with no model nothing can be sent", async () => {
  const { sent } = open({ "/assistant/models": models(null, null) });

  expect(await screen.findByText(/No model is available/)).toBeDefined();
  fireEvent.change(box(), { target: { value: "Hello?" } });
  fireEvent.keyDown(box(), { key: "Enter" });

  const button = screen.getByRole("button", { name: "Ask" });
  expect(button.getAttribute("aria-disabled")).toBe("true");
  expect(questions(sent)).toEqual([]);
});

test("at the cloud limit answers come from this computer", async () => {
  open({ "/assistant/models": models(LOCAL, { ...CLOUD, paused: true }) });

  expect(await screen.findByText(/cloud limit is reached/)).toBeDefined();
  expect(
    screen.getByRole("option", { name: "Claude, in the cloud" }),
  ).toHaveProperty("disabled", true);
});

test("the conversation is kept while a note is open", async () => {
  const { screen: view } = open();
  await ask("First?");
  fireEvent.click(await screen.findByRole("link", { name: POINT.note_name }));
  view.unmount();

  render(<AssistantScreen />);

  expect(screen.getByRole("heading", { name: "First?" })).toBeDefined();
  expect(document.activeElement?.textContent).toBe(POINT.note_name);
});
