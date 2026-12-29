/** Lets the parts of a note's screen that list links read them again. */
import { useEffect } from "react";

const CHANGED = "sonder:links-changed";

/** Which part made the change. It has shown it already. */
export type ChangedBy = "map" | "panel";

export function announceLinksChanged(by: ChangedBy): void {
  window.dispatchEvent(new CustomEvent(CHANGED, { detail: by }));
}

/** Calls `onChange` when the other part changes a link. It must keep its identity. */
export function useLinksChanged(
  self: ChangedBy,
  onChange: () => unknown,
): void {
  useEffect(() => {
    function changed(event: Event) {
      if (event instanceof CustomEvent && event.detail !== self) {
        onChange();
      }
    }
    window.addEventListener(CHANGED, changed);
    return () => {
      window.removeEventListener(CHANGED, changed);
    };
  }, [self, onChange]);
}
