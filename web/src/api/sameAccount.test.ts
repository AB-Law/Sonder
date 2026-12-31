import { afterEach, expect, test, vi } from "vitest";

import { setOwner } from "../shared/unsentStore";
import { preferencesCurrent } from "./client";
import { client } from "./generated/client.gen";
import { tab } from "./sameAccount";

afterEach(() => {
  setOwner(null);
  vi.restoreAllMocks();
});

function answering(reply: Response): Request[] {
  const requests: Request[] = [];
  client.setConfig({
    baseUrl: "http://app.test/api",
    fetch: (input, init) => {
      requests.push(new Request(input, init));
      return Promise.resolve(reply);
    },
  });
  return requests;
}

test("a call names the account the tab shows", async () => {
  const requests = answering(Response.json({}));
  setOwner("asha@example.com");

  await preferencesCurrent();

  expect(requests[0]?.headers.get("Sonder-Account")).toBe("asha%40example.com");
});

test("when another account has signed in since, the tab opens again", async () => {
  const openAgain = vi.spyOn(tab, "openAgain").mockImplementation(() => null);
  answering(
    Response.json(
      {},
      { status: 401, headers: { "Sonder-Account-Changed": "true" } },
    ),
  );

  await preferencesCurrent();

  expect(openAgain).toHaveBeenCalledOnce();
});

test("any other refusal leaves the tab as it is", async () => {
  const openAgain = vi.spyOn(tab, "openAgain").mockImplementation(() => null);
  answering(Response.json({}, { status: 401 }));

  await preferencesCurrent();

  expect(openAgain).not.toHaveBeenCalled();
});
