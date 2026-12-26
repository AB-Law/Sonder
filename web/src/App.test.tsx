import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { App } from "./App";

afterEach(cleanup);

test("the app shows its name", () => {
  render(<App />);

  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Sonder");
});
