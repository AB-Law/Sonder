/**
 * The search screen's address, /#search, the box that opens over any other
 * screen, and the shortcut to them. What was searched for is not in the
 * address, so words never end up in the browser's list of addresses.
 */
import { useEffect, useSyncExternalStore } from "react";

import { goTo, onAddressChange } from "./noteAddress";

export const SEARCH_ADDRESS = "#search";

export function openSearch(): void {
  if (window.location.hash !== SEARCH_ADDRESS) {
    goTo(`/${SEARCH_ADDRESS}`, null);
  }
}

function isSearch(): boolean {
  return window.location.hash === SEARCH_ADDRESS;
}

export function useSearchRequested(): boolean {
  return useSyncExternalStore(onAddressChange, isSearch);
}

/** The box on the search screen, which the shortcut goes to there. */
export const SEARCH_BOX_ID = "search-words";

let boxOpen = false;
const listeners = new Set<() => void>();

function setBox(open: boolean): void {
  boxOpen = open;
  listeners.forEach((listener) => {
    listener();
  });
}

function watchBox(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function useSearchBoxOpen(): boolean {
  return useSyncExternalStore(watchBox, () => boxOpen);
}

export function closeSearchBox(): void {
  setBox(false);
}

/** Opens the box, or on the search screen goes to the box that is there. */
export function showSearch(): void {
  if (isSearch()) {
    document.getElementById(SEARCH_BOX_ID)?.focus();
    return;
  }
  // Another form is over the page, and keeps the keyboard.
  if (!document.querySelector("dialog[open]")) {
    setBox(true);
  }
}

function onShortcut(event: KeyboardEvent): void {
  const combined = event.ctrlKey || event.metaKey;
  if (!combined || event.altKey || event.key.toLowerCase() !== "k") {
    return;
  }
  // Ahead of the browser, which uses the same keys for its own search.
  event.preventDefault();
  showSearch();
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
