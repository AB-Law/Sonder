import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { ViewsSection } from "./ViewsSection";

afterEach(cleanup);

const change = async (done: Promise<boolean>) => done;

test("CLAM-10 shows its cost apart, and turns off", async () => {
  const sent = fakeApi({
    "GET /ai/views": {
      status: 200,
      body: { on: true, spent_microdollars: 120_000 },
    },
    "PUT /ai/views": { status: 204 },
  });
  render(<ViewsSection change={change} />);

  const found = await screen.findByRole("switch", { name: "Find my views" });
  expect(screen.getByText("$0.12")).toBeDefined();
  fireEvent.click(found);

  expect(await screen.findByText(/Views already found stay/)).toBeDefined();
  expect(sent.at(-1)).toMatchObject({ method: "PUT", body: '{"on":false}' });
});

test("offers to try again when it cannot be read", async () => {
  fakeApi({});
  render(<ViewsSection change={change} />);

  expect(await screen.findByText("This setting did not load.")).toBeDefined();
});
