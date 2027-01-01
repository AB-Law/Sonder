/**
 * The Library's addresses, such as #library/types. What is chosen is in the
 * address, so Back from a note returns to the same list.
 */
import { useMemo, useSyncExternalStore } from "react";

import { onAddressChange } from "./noteAddress";

export const LIBRARY_ADDRESS = "#library";
export const TYPES_ADDRESS = "#library/types";
export const ME_ADDRESS = "#library/me";
export const IMPORT_ADDRESS = "#library/import";
export const BIN_ADDRESS = "#library/bin";

export type NoteOrder = "recent" | "title";

/** How the list of notes is narrowed and ordered. */
export interface Chosen {
  collection: string | null;
  label: string | null;
  /** A type's ID, or "none" for the notes without one. */
  type: string | null;
  /** A space's ID, or "none" for the notes in no space. */
  space: string | null;
  order: NoteOrder;
}

export type LibraryPlace =
  | { tab: "me" }
  | { tab: "types" }
  | { tab: "import" }
  | { tab: "bin" }
  | { tab: "notes"; chosen: Chosen };

export function notesAddress(chosen: Partial<Chosen>): string {
  const query = new URLSearchParams();
  for (const key of ["collection", "label", "type", "space"] as const) {
    const value = chosen[key];
    if (value) {
      query.set(key, value);
    }
  }
  if (chosen.order === "title") {
    query.set("order", chosen.order);
  }
  const words = query.toString();
  return words ? `${LIBRARY_ADDRESS}?${words}` : LIBRARY_ADDRESS;
}

export function placeAt(hash: string): LibraryPlace | null {
  if (hash === ME_ADDRESS) {
    return { tab: "me" };
  }
  if (hash === TYPES_ADDRESS) {
    return { tab: "types" };
  }
  if (hash === IMPORT_ADDRESS) {
    return { tab: "import" };
  }
  if (hash === BIN_ADDRESS) {
    return { tab: "bin" };
  }
  const [path, words] = hash.split("?");
  if (path !== LIBRARY_ADDRESS) {
    return null;
  }
  const query = new URLSearchParams(words);
  return {
    tab: "notes",
    chosen: {
      collection: query.get("collection"),
      label: query.get("label"),
      type: query.get("type"),
      space: query.get("space"),
      order: query.get("order") === "title" ? "title" : "recent",
    },
  };
}

function currentHash(): string {
  return window.location.hash;
}

/** The part of the Library the address names, or null anywhere else. */
export function useLibraryPlace(): LibraryPlace | null {
  const hash = useSyncExternalStore(onAddressChange, currentHash);
  return useMemo(() => placeAt(hash), [hash]);
}
