/** Writes down what a note still has to send, and warns if that failed. */
import type { Unsent } from "../../shared/unsentStore";

export interface Keeper {
  write: (unsent: Unsent) => boolean;
  clear: () => void;
}

export function warnBeforeLeaving(event: BeforeUnloadEvent): void {
  event.preventDefault();
}

/** Says whether leaving the page now would lose nothing. */
export function keepSafe(
  keeper: Keeper | undefined,
  unsent: Omit<Unsent, "at">,
  untold: boolean,
): boolean {
  const waiting = unsent.request !== null || unsent.content !== null;
  let written = false;
  if (!waiting && !untold) {
    keeper?.clear();
  } else if (keeper) {
    written = keeper.write({ ...unsent, at: Date.now() });
  }
  const safe = !waiting || written;
  if (safe) {
    window.removeEventListener("beforeunload", warnBeforeLeaving);
  } else {
    window.addEventListener("beforeunload", warnBeforeLeaving);
  }
  return safe;
}
