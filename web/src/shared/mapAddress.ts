/** A note's map has the note's address plus #map, so Back leaves it. */
import { useSyncExternalStore } from "react";

import { goTo, notePath, onAddressChange } from "./noteAddress";

const MAP_HASH = "#map";

export function openMap(noteId: string): void {
  goTo(`${notePath(noteId)}${MAP_HASH}`, null);
}

function currentHash(): string {
  return window.location.hash;
}

/** Whether the address asks for the map of the note it names. */
export function useMapRequested(): boolean {
  return useSyncExternalStore(onAddressChange, currentHash) === MAP_HASH;
}
