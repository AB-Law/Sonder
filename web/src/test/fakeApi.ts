/** Stands in for the backend in component tests. */
import { client } from "../api/generated/client.gen";

interface Reply {
  status: number;
  body?: unknown;
}

/** "never" keeps the request waiting, and "down" means nothing answers. */
type Answer = Reply | "never" | "down";

export interface Sent {
  method: string;
  path: string;
  body: string;
}

function respond(answer: Answer): Promise<Response> {
  if (answer === "never") {
    return new Promise(() => undefined);
  }
  if (answer === "down") {
    return Promise.reject(new TypeError("Failed to fetch"));
  }
  const { status, body } = answer;
  return Promise.resolve(
    status === 204
      ? new Response(null, { status })
      : Response.json(body === undefined ? {} : body, { status }),
  );
}

/**
 * Answers each path with what the test gives, and records what was sent. A key
 * such as "POST /tags" answers that method only. Change the answers during a
 * test to change what happens next.
 */
export function fakeApi(answers: Record<string, Answer>): Sent[] {
  const sent: Sent[] = [];
  client.setConfig({
    // Outside a browser there is no page address to complete "/api" with.
    baseUrl: "http://app.test/api",
    fetch: async (input, init) => {
      const request = new Request(input, init);
      const path = new URL(request.url).pathname.replace("/api", "");
      const { method } = request;
      sent.push({ method, path, body: await request.text() });
      return respond(answers[`${method} ${path}`] ?? answers[path] ?? "down");
    },
  });
  return sent;
}

export const ACCOUNT = { name: "Sam", email: "sam@example.com" };
