/**
 * How a note is shown is part of its address: #split or #map, and neither for
 * writing. So a reload keeps the view, and Back returns to the one before.
 */
import { useSyncExternalStore } from "react";

import { goTo, notePath, onAddressChange } from "./noteAddress";

export type View = "write" | "split" | "map";

const HASHES: Record<View, string> = {
  write: "",
  split: "#split",
  map: "#map",
};

export function openView(noteId: string, view: View): void {
  // The state says whether the note is new, which a reload must still know.
  const state = window.history.state === "fresh" ? "fresh" : null;
  goTo(`${notePath(noteId)}${HASHES[view]}`, state);
}

function currentView(): View {
  const { hash } = window.location;
  if (hash === HASHES.map) {
    return "map";
  }
  return hash === HASHES.split ? "split" : "write";
}

export function useViewAddress(): View {
  return useSyncExternalStore(onAddressChange, currentView);
}
