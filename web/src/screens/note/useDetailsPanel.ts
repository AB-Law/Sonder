/** When the Details panel is open, and where the keyboard goes with it. */
import {
  useEffect,
  useRef,
  useState,
  type FocusEvent,
  type KeyboardEvent as PressedKey,
} from "react";

import { useMediaQuery } from "../../shared/useMediaQuery";

// Wider than this the panel has room beside the text. Narrower, it covers it.
// details.css uses the same width.
const BESIDE = "(min-width: 1001px)";

/** Open from the start where there is room, unless the view needs that room. */
export function useDetailsOpen(split: boolean) {
  const beside = useMediaQuery(BESIDE);
  return useState(() => beside && !split);
}

// AltGr arrives as Ctrl+Alt and types "\" on some keyboards.
function isToggle(event: KeyboardEvent): boolean {
  const command = event.ctrlKey || event.metaKey;
  return event.key === "\\" && command && !event.altKey && !event.repeat;
}

function useToggleKey(toggle: () => void) {
  useEffect(() => {
    function pressed(event: KeyboardEvent) {
      const { target } = event;
      const inDialog = target instanceof Element && target.closest("dialog");
      if (isToggle(event) && !inDialog) {
        event.preventDefault();
        toggle();
      }
    }
    document.addEventListener("keydown", pressed);
    return () => {
      document.removeEventListener("keydown", pressed);
    };
  }, [toggle]);
}

export function useDetailsPanel(
  open: boolean,
  onOpen: (open: boolean) => void,
) {
  const beside = useMediaQuery(BESIDE);
  const button = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLElement>(null);
  const closer = useRef<HTMLButtonElement>(null);

  // A panel that covers the text takes the keyboard with it.
  useEffect(() => {
    if (open && !beside) {
      closer.current?.focus();
    }
  }, [open, beside]);

  // Focus moves first, so that a field being left is still saved.
  function close() {
    button.current?.focus();
    onOpen(false);
  }

  useToggleKey(() => {
    if (!open) {
      onOpen(true);
    } else if (panel.current?.contains(document.activeElement)) {
      close();
    } else {
      onOpen(false);
    }
  });

  return {
    button,
    panel,
    closer,
    close,
    closeOnEscape: (event: PressedKey) => {
      if (open && event.key === "Escape") {
        close();
      }
    },
    // Tabbing out of a covering panel would put the focus out of sight.
    closeOnLeaving: (event: FocusEvent) => {
      const next = event.relatedTarget;
      if (!beside && next && !event.currentTarget.contains(next)) {
        onOpen(false);
      }
    },
  };
}
