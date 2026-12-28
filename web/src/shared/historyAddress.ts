/** A note's history has its own address, /notes/<id>/history. */
import { useSyncExternalStore } from "react";

import { goTo, notePath, onAddressChange } from "./noteAddress";

const HISTORY_PATH = /^\/notes\/([0-9a-f-]{36})\/history$/;

export function historyPath(noteId: string): string {
  return `${notePath(noteId)}/history`;
}

export function openHistory(noteId: string): void {
  goTo(historyPath(noteId), null);
}

function currentNote(): string | null {
  return HISTORY_PATH.exec(window.location.pathname)?.[1] ?? null;
}

/** The note whose history the address asks for, or null anywhere else. */
export function useHistoryAddress(): string | null {
  return useSyncExternalStore(onAddressChange, currentNote);
}
