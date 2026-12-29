import { expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { syncLinks } from "./linkSync";

const TARGET = "55555555-5555-4555-8555-555555555555";
const FIRST = "33333333-3333-4333-8333-333333333333";
const SECOND = "44444444-4444-4444-8444-444444444444";
const LINK = "66666666-6666-4666-8666-666666666666";

function content(...paragraphs: string[]) {
  const mention = { type: "noteLink", attrs: { noteId: TARGET, name: "Map" } };
  const item = paragraphs.map((id) => ({
    type: "paragraph",
    attrs: { id },
    content: [mention],
  }));
  // Inside a list, to show the paragraph is found however deep it is.
  return { type: "doc", content: [{ type: "bulletList", content: item }] };
}

function api(note: string, passage: string | null) {
  const link = {
    id: LINK,
    to_note_id: TARGET,
    passage_id: passage,
    kind: "causes",
  };
  return fakeApi({
    [`GET /notes/${note}/links`]: {
      status: 200,
      body: [{ link, target_name: "Map" }],
    },
    [`/links/${LINK}`]: { status: 204 },
    "POST /links": { status: 201, body: {} },
  });
}

function calls(sent: { method: string; path: string }[]) {
  return sent.map(({ method, path }) => `${method} ${path}`);
}

test("a link that moved is made again, saying the same", async () => {
  const sent = api("moved", FIRST);

  await syncLinks("moved", content(SECOND));

  expect(calls(sent)).toEqual([
    "GET /notes/moved/links",
    `DELETE /links/${LINK}`,
    "POST /links",
  ]);
  expect(JSON.parse(sent[2]?.body ?? "")).toMatchObject({
    passage_id: SECOND,
    kind: "causes",
  });
});

test("removing the last mention removes the link", async () => {
  const sent = api("removed", FIRST);

  await syncLinks("removed", { type: "doc", content: [] });

  expect(calls(sent)).toContain(`DELETE /links/${LINK}`);
  expect(calls(sent)).not.toContain("POST /links");
});

test("a link made elsewhere is left alone", async () => {
  const sent = api("elsewhere", null);

  await syncLinks("elsewhere", { type: "doc", content: [] });

  expect(calls(sent)).toEqual(["GET /notes/elsewhere/links"]);
});

test("saves that change no link ask nothing", async () => {
  const sent = api("same", FIRST);

  await syncLinks("same", content(FIRST));
  await syncLinks("same", content(FIRST));

  expect(sent).toHaveLength(1);
});

test("a failed attempt is made again at the next save", async () => {
  const sent = fakeApi({});

  await syncLinks("failed", content(FIRST));
  await syncLinks("failed", content(FIRST));

  expect(sent).toHaveLength(2);
});

test("a link AI made is not removed by a save", async () => {
  const link = {
    id: LINK,
    to_note_id: TARGET,
    passage_id: FIRST,
    origin: "ai",
  };
  const sent = fakeApi({
    "GET /notes/inferred/links": {
      status: 200,
      body: [{ link, target_name: "Map" }],
    },
  });

  await syncLinks("inferred", { type: "doc", content: [] });

  expect(calls(sent)).toEqual(["GET /notes/inferred/links"]);
});
