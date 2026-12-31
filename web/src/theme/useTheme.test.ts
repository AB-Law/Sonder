import { cleanup, renderHook } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import type { Theme } from "../api/client";
import { useTheme } from "./useTheme";

/** The two title bar colours, as index.html has them. */
function addTitleBar() {
  return ["light", "dark"].map((scheme) => {
    const meta = document.createElement("meta");
    meta.name = "theme-color";
    meta.dataset.scheme = scheme;
    meta.media = `(prefers-color-scheme: ${scheme})`;
    document.head.append(meta);
    return meta;
  });
}

afterEach(() => {
  cleanup();
  document.head.replaceChildren();
});

test("the title bar takes the chosen theme's colour", () => {
  const metas = addTitleBar();
  const chosen = renderHook(
    ({ theme }: { theme: Theme }) => {
      useTheme(theme);
    },
    { initialProps: { theme: "system" } },
  );
  const media = () => metas.map((meta) => meta.media);

  chosen.rerender({ theme: "light" });
  expect(media()).toEqual(["all", "not all"]);

  chosen.rerender({ theme: "system" });
  expect(media()).toEqual([
    "(prefers-color-scheme: light)",
    "(prefers-color-scheme: dark)",
  ]);
});
