import type { Loaded } from "../../shared/useLoad";
import type { Answer } from "./Outcome";
import { MOST } from "./searchApi";

/** How the search is going, to show and to read out. */
export function counted(typed: boolean, state: Loaded<Answer>): string {
  if (!typed || state.kind === "failed") {
    return "";
  }
  // An answer for no words is left over from before anything was typed.
  if (state.kind === "loading" || !state.value.words) {
    return "Loading results…";
  }
  const { length } = state.value.matches;
  if (length === MOST) {
    return `The first ${String(MOST)} results`;
  }
  return length === 1 ? "1 result" : `${String(length)} results`;
}
