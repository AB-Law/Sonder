import { expect, test } from "vitest";

import { healthAlive } from "./client";

test("the client has a typed call for GET /health", async () => {
  const requests: Request[] = [];
  const fakeFetch: typeof fetch = (input, init) => {
    requests.push(new Request(input, init));
    return Promise.resolve(Response.json({ status: "ok" }));
  };

  const { data } = await healthAlive({
    // Outside a browser there is no page address to complete "/api" with.
    baseUrl: "http://app.test/api",
    fetch: fakeFetch,
  });

  expect(data?.status).toBe("ok");
  expect(requests.map((request) => [request.method, request.url])).toEqual([
    ["GET", "http://app.test/api/health"],
  ]);
});
