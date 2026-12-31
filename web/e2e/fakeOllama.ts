/**
 * A pretend Ollama, so a whole question can be answered with no real model. It
 * quotes the first passage that holds the marker the question ends with.
 */
import { createServer, type IncomingMessage, type Server } from "node:http";

import { expect, type Page } from "@playwright/test";

const PORT = 47315;

/** Makes it the account's own model, whatever an earlier test chose. */
export async function chooseOllama(page: Page) {
  const chosen = await page.request.put("/api/ai/local", {
    data: {
      address: `http://127.0.0.1:${String(PORT)}`,
      message_type: "openai",
      model: "stand-in",
    },
  });
  expect(chosen.ok()).toBe(true);
}

export const MODEL_REPLY = "You wrote about it.";

async function read(request: IncomingMessage): Promise<string> {
  let body = "";
  for await (const part of request) {
    body += String(part);
  }
  return body;
}

interface Asked {
  passages: string[];
  question: string;
  earlier: unknown[];
}

function field(from: unknown, name: string): unknown {
  if (typeof from !== "object" || from === null) {
    return undefined;
  }
  return new Map(Object.entries(from)).get(name);
}

function list(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

/** The last message of a chat request holds the passages and the question. */
function askedIn(body: string): Asked {
  const chat: unknown = JSON.parse(body);
  const content = field(list(field(chat, "messages")).at(-1), "content");
  const asked: unknown = JSON.parse(String(content));
  return {
    passages: list(field(asked, "passages")).map(String),
    question: String(field(asked, "question")),
    earlier: list(field(asked, "earlier")),
  };
}

function answer(body: string, received: Asked[]): object {
  const asked = askedIn(body);
  received.push(asked);
  const marker = asked.question.replace("?", "").split(" ").at(-1) ?? "";
  const passage = asked.passages.findIndex((text) => text.includes(marker));
  const points =
    passage < 0
      ? []
      : [{ says: MODEL_REPLY, passage, quote: asked.passages[passage] }];
  const content = JSON.stringify({ needs_every_note: false, points });
  return { message: { role: "assistant", content } };
}

/** `received` fills with what the model was sent, question by question. */
export async function startOllama() {
  const received: Asked[] = [];
  const server: Server = createServer((request, response) => {
    void read(request).then((body) => {
      const replies: Record<string, () => object> = {
        "/api/version": () => ({ version: "0.0.0" }),
        "/api/show": () => ({}),
        "/api/chat": () => answer(body, received),
      };
      const reply = replies[request.url ?? ""];
      response.writeHead(reply ? 200 : 404);
      response.end(JSON.stringify(reply?.() ?? {}));
    });
  });
  await new Promise<void>((ready) => {
    server.listen(PORT, "127.0.0.1", ready);
  });
  const stop = () => {
    server.closeAllConnections();
    server.close();
  };
  return { received, stop };
}
