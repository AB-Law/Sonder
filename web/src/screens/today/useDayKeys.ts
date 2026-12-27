import { useEffect } from "react";

const TYPING = "[contenteditable], input, select, textarea";

/** [ and ] move a day, except while typing. */
export function useDayKeys(previous: () => void, next: (() => void) | null) {
  useEffect(() => {
    const press = (event: KeyboardEvent) => {
      const { target, key, ctrlKey, metaKey } = event;
      const typing = target instanceof Element && target.closest(TYPING);
      if (typing || ctrlKey || metaKey) {
        return;
      }
      if (key === "[") {
        previous();
      }
      if (key === "]") {
        next?.();
      }
    };
    document.addEventListener("keydown", press);
    return () => {
      document.removeEventListener("keydown", press);
    };
  }, [previous, next]);
}
