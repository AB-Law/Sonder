import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { PrivacyScreen } from "./PrivacyScreen";

afterEach(cleanup);

test("it says who can read what is stored", () => {
  fakeApi({ "/privacy-contact": "never" });
  render(<PrivacyScreen />);

  expect(
    screen.getByText("Whoever runs this server can read what you store here"),
  ).toBeDefined();
  expect(screen.getByText(/ask the person who invited you/)).toBeDefined();
});

test("it shows the contact the server gives", async () => {
  fakeApi({
    "/privacy-contact": {
      status: 200,
      body: { contact: "help@sonder.example" },
    },
  });
  render(<PrivacyScreen />);

  expect(
    await screen.findByText("Questions: help@sonder.example"),
  ).toBeDefined();
});
