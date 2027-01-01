import { useEffect } from "react";

const TYPING = "[contenteditable], input, select, textarea";

/** Typing, and answering a dialog, keep their own keys. */
function isBusy(target: EventTarget | null): boolean {
  return (
    target instanceof Element && target.closest(`${TYPING}, dialog`) !== null
  );
}

/** [ and ] move back and on, except while typing. */
export function useDayKeys(previous: () => void, next: () => void) {
  useEffect(() => {
    const press = (event: KeyboardEvent) => {
      const { target, key, ctrlKey, metaKey } = event;
      if (isBusy(target) || ctrlKey || metaKey) {
        return;
      }
      if (key === "[") {
        previous();
      }
      if (key === "]") {
        next();
      }
    };
    document.addEventListener("keydown", press);
    return () => {
      document.removeEventListener("keydown", press);
    };
  }, [previous, next]);
}
