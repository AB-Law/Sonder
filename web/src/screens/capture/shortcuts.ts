/**
 * The keys that open the capture box. A single letter can be set off by speech
 * input or a slip, so it can be turned off (WCAG 2.1.4). The choice is kept on
 * this device.
 */
import { useEffect, useState } from "react";

const LETTER_OFF = "sonder:capture-letter-off";

// Where a key press is writing or choosing, not a command.
const TYPING = "input, textarea, select, dialog, [contenteditable]";

function isChord(event: KeyboardEvent): boolean {
  return (
    event.code === "Space" && event.shiftKey && (event.ctrlKey || event.metaKey)
  );
}

function isLetter(event: KeyboardEvent): boolean {
  if (event.ctrlKey || event.metaKey || event.altKey || event.repeat) {
    return false;
  }
  const { target } = event;
  const typing = target instanceof Element && target.closest(TYPING) !== null;
  return !typing && event.key.toLowerCase() === "c";
}

export function useCaptureShortcuts(open: () => void) {
  const [letter, setLetter] = useState(
    () => window.localStorage.getItem(LETTER_OFF) === null,
  );

  useEffect(() => {
    function pressed(event: KeyboardEvent) {
      if (isChord(event) || (letter && isLetter(event))) {
        event.preventDefault();
        open();
      }
    }
    document.addEventListener("keydown", pressed);
    return () => {
      document.removeEventListener("keydown", pressed);
    };
  }, [letter, open]);

  function chooseLetter(on: boolean) {
    if (on) {
      window.localStorage.removeItem(LETTER_OFF);
    } else {
      window.localStorage.setItem(LETTER_OFF, "yes");
    }
    setLetter(on);
  }

  return { letter, chooseLetter };
}
