/** The graph of everything is at /#explore, around one note /#explore/<id>. */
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

function atEverything(): boolean {
  return window.location.hash === "#explore";
}

export function useEverythingRequested(): boolean {
  return useSyncExternalStore(onAddressChange, atEverything);
}
