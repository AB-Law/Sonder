import { beforeEach, expect, test, vi } from "vitest";

import { setOwner, unsentOf } from "../../shared/unsentStore";
import { fakeApi } from "../../test/fakeApi";
import { forgetSavers, saverFor, sendUnsent, waitingText } from "./savers";

const NOTE = "11111111-1111-4111-8111-111111111111";
const BASE = "22222222-2222-4222-8222-222222222222";
const VERSIONS = `/notes/${NOTE}/versions`;
const SAM = "sam@example.com";
const STORED = { status: 200, body: { version: {}, unseen: null } };

beforeEach(() => {
  setOwner(SAM);
});

function doc(text: string) {
  return { textContent: text, toJSON: () => ({ type: "doc", text }) };
}

/** Writes while nothing answers, then forgets the tab, as closing it would. */
async function writeAndClose(text: string) {
  const sent = fakeApi({ [VERSIONS]: "down" });
  const saver = saverFor(NOTE, BASE);
  saver.changed(doc(text));
  await saver.finish();
  forgetSavers();
  return sent;
}

/** The saves among what was sent. */
function bodies(sent: { method: string; body: string }[]): unknown[] {
  return sent
    .filter(({ method }) => method === "POST")
    .map(({ body }): unknown => JSON.parse(body));
}

test("a change is kept on the device before it is sent", () => {
  const sent = fakeApi({ [VERSIONS]: "never" });

  saverFor(NOTE, BASE).changed(doc("a"));

  expect(sent).toEqual([]);
  expect(unsentOf(SAM)).toMatchObject([[{}, { content: { text: "a" } }]]);
});

test("after closing, the same save is sent, and then forgotten", async () => {
  const before = await writeAndClose("a");
  const after = fakeApi({ [VERSIONS]: STORED });

  await sendUnsent();

  await vi.waitFor(() => {
    expect(unsentOf(SAM)).toEqual([]);
  });
  expect(bodies(after)).toEqual(bodies(before).slice(0, 1));
});

test("text still waiting can be opened with no connection", async () => {
  await writeAndClose("a");

  await sendUnsent();

  expect(waitingText(NOTE)).toEqual({
    content: { type: "doc", text: "a" },
    versionId: BASE,
  });
});

test("another account neither sees nor sends it", async () => {
  await writeAndClose("private");
  const sent = fakeApi({ [VERSIONS]: STORED });
  setOwner("alex@example.com");

  await sendUnsent();

  expect(waitingText(NOTE)).toBeNull();
  expect(sent).toEqual([]);
  expect(unsentOf(SAM)).toHaveLength(1);
});

test("a saver stops sending once its account has left", async () => {
  const sent = fakeApi({ [VERSIONS]: STORED });
  const saver = saverFor(NOTE, BASE);
  saver.changed(doc("a"));
  setOwner(null);

  await saver.finish();

  expect(sent).toEqual([]);
  expect(saver.snapshot().status).toBe("signed-out");
});

test("a conflict found with no editor open is told at the next opening", async () => {
  await writeAndClose("a");
  fakeApi({
    [VERSIONS]: { status: 200, body: { version: {}, unseen: {} } },
  });
  await sendUnsent();
  await vi.waitFor(() => {
    expect(unsentOf(SAM)).toMatchObject([[{}, { conflict: true }]]);
  });
  forgetSavers();
  await sendUnsent();

  const saver = saverFor(NOTE, BASE);
  expect(saver.snapshot().conflict).toBe(true);
  saver.watch(vi.fn());
  expect(unsentOf(SAM)).toEqual([]);
});

test("text the browser cannot keep is warned about", () => {
  fakeApi({ [VERSIONS]: "never" });
  const full = vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
    throw new DOMException("full", "QuotaExceededError");
  });
  const saver = saverFor(NOTE, BASE);

  saver.changed(doc("a"));

  const leave = new Event("beforeunload", { cancelable: true });
  window.dispatchEvent(leave);
  expect(leave.defaultPrevented).toBe(true);
  expect(saver.snapshot().kept).toBe(false);
  full.mockRestore();
});
