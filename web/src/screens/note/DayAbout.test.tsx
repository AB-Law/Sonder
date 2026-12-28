import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import type { PrivacyDetail } from "../../api/client";
import { fakeApi } from "../../test/fakeApi";
import { DayAbout } from "./DayAbout";
import { tellPrivacy } from "./privacyChanges";

afterEach(cleanup);

function detail(level: PrivacyDetail["level"]): PrivacyDetail {
  return { setting: "default", level, place: "journal", held_back: [] };
}

test("it follows the level the server says, and later changes", async () => {
  fakeApi({
    "/notes/n1/privacy": { status: 200, body: detail("local_only") },
  });
  render(<DayAbout noteId="n1" />);
  await screen.findByText("No cloud AI reads this");

  act(() => {
    tellPrivacy("another", detail("no_ai"));
  });
  expect(screen.getByText("No cloud AI reads this")).toBeDefined();
  act(() => {
    tellPrivacy("n1", detail("cloud_allowed"));
  });

  expect(screen.getByText("A cloud AI may read this")).toBeDefined();
});

test("it claims nothing when the server does not answer", () => {
  fakeApi({});
  const { container } = render(<DayAbout noteId="n1" />);

  expect(container.textContent).toBe("");
});
