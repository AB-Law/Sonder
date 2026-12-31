import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { LONGEST_WAIT_MS, NoteSaver, PAUSE_MS, RETRY_MS } from "./noteSaver";

const NOTE = "11111111-1111-4111-8111-111111111111";
const BASE = "22222222-2222-4222-8222-222222222222";
const VERSIONS = `/notes/${NOTE}/versions`;
const STORED = { status: 200, body: { version: {}, unseen: null } };

// Only the clock is faked, so that requests are still answered.
beforeEach(() => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "Date"] });
});
afterEach(() => {
  vi.useRealTimers();
});

function doc(text: string) {
  return { textContent: text, toJSON: () => ({ type: "doc", text }) };
}

function saverFor(versionId: string | null) {
  return new NoteSaver({ noteId: NOTE, versionId, onStored: vi.fn() });
}

/** Lets the timers run, and the requests they start be answered. */
async function after(ms: number) {
  await vi.advanceTimersByTimeAsync(ms);
  for (let turn = 0; turn < 20; turn++) {
    await new Promise((done) => setImmediate(done));
  }
}

function bodies(sent: { body: string }[]): unknown[] {
  return sent.map(({ body }): unknown => JSON.parse(body));
}

test("an empty new note is not stored", () => {
  const sent = fakeApi({});
  const saver = saverFor(null);

  saver.changed(doc(""));
  saver.flush();

  expect(sent).toEqual([]);
  expect(saver.snapshot().status).toBe("untouched");
});

test("it saves after a pause, then from the version it saved", async () => {
  const sent = fakeApi({ [VERSIONS]: STORED });
  const saver = saverFor(BASE);

  saver.changed(doc("a"));
  expect(saver.snapshot().status).toBe("saving");
  await after(PAUSE_MS);
  expect(saver.snapshot().status).toBe("saved");
  saver.changed(doc("ab"));
  await after(PAUSE_MS);

  const [first, second] = bodies(sent);
  expect(first).toMatchObject({ based_on_id: BASE });
  expect(second).toMatchObject({ content: { text: "ab" } });
  expect(second).not.toHaveProperty("based_on_id", BASE);
});

test("typing that never pauses is still saved", () => {
  const sent = fakeApi({ [VERSIONS]: "never" });
  const saver = saverFor(BASE);

  for (let typed = 0; typed <= LONGEST_WAIT_MS; typed += PAUSE_MS / 2) {
    saver.changed(doc("a".repeat(typed + 1)));
    vi.advanceTimersByTime(PAUSE_MS / 2);
  }

  return vi.waitFor(() => {
    expect(sent).toHaveLength(1);
  });
});

test("a save with no answer is sent again unchanged, then the rest", async () => {
  const answers: Parameters<typeof fakeApi>[0] = { [VERSIONS]: "down" };
  const sent = fakeApi(answers);
  const saver = saverFor(BASE);

  saver.changed(doc("a"));
  await after(PAUSE_MS);
  expect(saver.snapshot().status).toBe("offline");
  saver.changed(doc("ab"));
  answers[VERSIONS] = STORED;
  await after(RETRY_MS);
  await after(PAUSE_MS);

  const [first, again, rest] = bodies(sent);
  expect(again).toEqual(first);
  expect(rest).toMatchObject({ content: { text: "ab" } });
  expect(saver.snapshot().status).toBe("saved");
});

test.each([
  [401, "signed-out"],
  [500, "offline"],
  [507, "full"],
  [422, "refused"],
])("an answer of %i shows as %s", async (status, shown) => {
  fakeApi({ [VERSIONS]: { status } });
  const saver = saverFor(BASE);

  saver.changed(doc("a"));
  await after(PAUSE_MS);

  expect(saver.snapshot().status).toBe(shown);
});

test("leaving with unsaved text asks first, and not once it is saved", async () => {
  fakeApi({ [VERSIONS]: STORED });
  const saver = saverFor(BASE);
  const leave = () => {
    const event = new Event("beforeunload", { cancelable: true });
    window.dispatchEvent(event);
    return event.defaultPrevented;
  };

  saver.changed(doc("a"));
  expect(leave()).toBe(true);
  await after(PAUSE_MS);
  expect(leave()).toBe(false);
});

test("a text stored elsewhere is reported", async () => {
  fakeApi({
    [VERSIONS]: { status: 200, body: { version: {}, unseen: {} } },
  });
  const saver = saverFor(BASE);

  saver.changed(doc("a"));
  await after(PAUSE_MS);

  expect(saver.snapshot().conflict).toBe(true);
});
