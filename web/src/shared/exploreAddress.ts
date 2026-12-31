/** The graph around one note has an address, /#explore/<id>. */
import { useSyncExternalStore } from "react";

import { goTo, onAddressChange } from "./noteAddress";

const EXPLORE = /^#explore\/([0-9a-f-]{36})$/;

export function openExplore(noteId: string): void {
  goTo(`/#explore/${noteId}`, null);
}

function exploredNote(): string | null {
  return EXPLORE.exec(window.location.hash)?.[1] ?? null;
}

/** The note the address explores, or null anywhere else. */
export function useExploreAddress(): string | null {
  return useSyncExternalStore(onAddressChange, exploredNote);
}
