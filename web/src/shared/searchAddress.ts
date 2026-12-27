/**
 * The search screen's address, /#search, and its shortcut. What was searched
 * for is not in it, so words never end up in the browser's list of addresses.
 */
import { useEffect, useSyncExternalStore } from "react";

import { onAddressChange } from "./noteAddress";

export const SEARCH_ADDRESS = "#search";

export function openSearch(): void {
  if (window.location.hash !== SEARCH_ADDRESS) {
    window.history.pushState(null, "", `/${SEARCH_ADDRESS}`);
    // The other screens listen for this to see that the address moved.
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  }
}

function isSearch(): boolean {
  return window.location.hash === SEARCH_ADDRESS;
}

export function useSearchRequested(): boolean {
  return useSyncExternalStore(onAddressChange, isSearch);
}

/** The box the shortcut goes to when search is already open. */
export const SEARCH_BOX_ID = "search-words";

function onShortcut(event: KeyboardEvent): void {
  const combined = event.ctrlKey || event.metaKey;
  if (!combined || event.altKey || event.key.toLowerCase() !== "k") {
    return;
  }
  // Ahead of the browser, which uses the same keys for its own search.
  event.preventDefault();
  openSearch();
  document.getElementById(SEARCH_BOX_ID)?.focus();
}

/** Ctrl K, or Command K on a Mac, opens search from any screen. */
export function useSearchShortcut(): void {
  useEffect(() => {
    document.addEventListener("keydown", onShortcut);
    return () => {
      document.removeEventListener("keydown", onShortcut);
    };
  }, []);
}
