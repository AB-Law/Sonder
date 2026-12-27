/**
 * The Library's addresses, such as #library/types. What is chosen is in the
 * address, so Back from a note returns to the same list.
 */
import { useMemo, useSyncExternalStore } from "react";

import { onAddressChange } from "./noteAddress";

export const LIBRARY_ADDRESS = "#library";
export const TYPES_ADDRESS = "#library/types";

export interface Chosen {
  collection: string | null;
  label: string | null;
}

export type LibraryPlace = { tab: "types" } | { tab: "notes"; chosen: Chosen };

export function notesAddress({ collection, label }: Chosen): string {
  const query = new URLSearchParams();
  if (collection) {
    query.set("collection", collection);
  }
  if (label) {
    query.set("label", label);
  }
  const words = query.toString();
  return words ? `${LIBRARY_ADDRESS}?${words}` : LIBRARY_ADDRESS;
}

export function placeAt(hash: string): LibraryPlace | null {
  if (hash === TYPES_ADDRESS) {
    return { tab: "types" };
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
