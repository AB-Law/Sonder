import { useEffect } from "react";

import type { Theme } from "../api/client";

/**
 * index.html has a title bar colour for light and one for dark. A chosen theme
 * uses its own, whatever the computer is set to.
 */
function colourTitleBar(theme: Theme): void {
  const metas = document.querySelectorAll<HTMLMetaElement>(
    'meta[name="theme-color"]',
  );
  for (const meta of metas) {
    const { scheme = "" } = meta.dataset;
    if (theme === "system") {
      meta.media = `(prefers-color-scheme: ${scheme})`;
    } else {
      meta.media = scheme === theme ? "all" : "not all";
    }
  }
}

/**
 * Sets the data-theme that theme.css reads. Without one, as for "system" and
 * for someone signed out, the app follows the computer.
 */
export function useTheme(theme: Theme): void {
  useEffect(() => {
    const root = document.documentElement;
    if (theme !== "system") {
      root.dataset.theme = theme;
    }
    colourTitleBar(theme);
    return () => {
      delete root.dataset.theme;
      colourTitleBar("system");
    };
  }, [theme]);
}
