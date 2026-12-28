/** The phone's "More" list: Escape or a press elsewhere closes it. */
import { useEffect, useRef, useState } from "react";

export function useMore() {
  const [open, setOpen] = useState(false);
  const area = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    function key(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
        button.current?.focus();
      }
    }
    // Also when focus is moved out with the Tab key.
    function elsewhere(event: Event) {
      const { target } = event;
      if (target instanceof Node && !area.current?.contains(target)) {
        setOpen(false);
      }
    }
    document.addEventListener("keydown", key);
    document.addEventListener("pointerdown", elsewhere);
    document.addEventListener("focusin", elsewhere);
    return () => {
      document.removeEventListener("keydown", key);
      document.removeEventListener("pointerdown", elsewhere);
      document.removeEventListener("focusin", elsewhere);
    };
  }, [open]);

  return {
    open,
    area,
    button,
    toggle: () => {
      setOpen(!open);
    },
    close: () => {
      setOpen(false);
    },
  };
}
