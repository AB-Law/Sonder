/** Lets the editor hand its keys to the open picker first. */
import { useLayoutEffect, type RefObject } from "react";

/** Says whether the picker used the key. */
export type PickerKeys = (event: KeyboardEvent) => boolean;

interface Actions {
  open: boolean;
  /** Nothing to choose, so Enter and the arrows belong to the text. */
  empty: boolean;
  move: (step: number) => void;
  pick: () => void;
  close: () => void;
}

const STEPS: Record<string, number> = { ArrowDown: 1, ArrowUp: -1 };

function choosing(event: KeyboardEvent, actions: Actions): boolean {
  // An empty list, or a shortcut: the key is for the text.
  if (actions.empty || event.shiftKey || event.ctrlKey || event.metaKey) {
    return false;
  }
  const step = STEPS[event.key];
  if (step !== undefined) {
    actions.move(step);
    return true;
  }
  if (event.key === "Enter" || event.key === "Tab") {
    actions.pick();
    return true;
  }
  return false;
}

function handle(event: KeyboardEvent, actions: Actions): boolean {
  if (!actions.open) {
    return false;
  }
  if (event.key === "Escape") {
    actions.close();
    return true;
  }
  return choosing(event, actions);
}

export function usePickerKeys(
  keysRef: RefObject<PickerKeys | null>,
  actions: Actions,
): void {
  useLayoutEffect(() => {
    keysRef.current = (event) => handle(event, actions);
    return () => {
      keysRef.current = null;
    };
  });
}
