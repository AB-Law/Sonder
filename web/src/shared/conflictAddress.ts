/** Choosing between two versions has its own address, /notes/<id>/conflict. */
import { useSyncExternalStore } from "react";

import { goTo, notePath, onAddressChange } from "./noteAddress";

const CONFLICT_PATH = /^\/notes\/([0-9a-f-]{36})\/conflict$/;

export function openConflict(noteId: string): void {
  goTo(`${notePath(noteId)}/conflict`, null);
}

function currentNote(): string | null {
  return CONFLICT_PATH.exec(window.location.pathname)?.[1] ?? null;
}

/** The note whose two versions the address asks for, or null anywhere else. */
export function useConflictAddress(): string | null {
  return useSyncExternalStore(onAddressChange, currentNote);
}
