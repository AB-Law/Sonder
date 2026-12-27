import { useEffect } from "react";

import type { Theme } from "../api/client";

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
    return () => {
      delete root.dataset.theme;
    };
  }, [theme]);
}
