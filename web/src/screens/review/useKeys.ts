/** A approves, R rejects, E edits and U undoes, unless you are typing. */
import { useLayoutEffect } from "react";

// Where a key press is writing or choosing, not a command.
const TYPING = "input, textarea, select, dialog, [contenteditable]";

export type Keys = Record<"a" | "r" | "e" | "u", () => void>;

function isKey(key: string): key is keyof Keys {
  return key === "a" || key === "r" || key === "e" || key === "u";
}

export function useKeys(keys: Keys, on: boolean): void {
  // In the same step as the screen changes: with useEffect, a key pressed just
  // after a question or an answer showed was lost.
  useLayoutEffect(() => {
    function pressed(event: KeyboardEvent) {
      // A held key must not answer the next question too.
      if (event.ctrlKey || event.metaKey || event.altKey || event.repeat) {
        return;
      }
      const { target } = event;
      if (target instanceof Element && target.closest(TYPING)) {
        return;
      }
      const key = event.key.toLowerCase();
      if (isKey(key)) {
        event.preventDefault();
        keys[key]();
      }
    }
    if (!on) {
      return;
    }
    document.addEventListener("keydown", pressed);
    return () => {
      document.removeEventListener("keydown", pressed);
    };
  }, [keys, on]);
}
