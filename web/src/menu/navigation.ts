/** Following the menu without loading the page again. */
import { useSyncExternalStore, type MouseEvent } from "react";

import { goTo, onAddressChange } from "../shared/noteAddress";
import { showSearch } from "../shared/searchAddress";
import { placeOf, SEARCH, type PlaceId } from "./places";

function currentPlace(): PlaceId | null {
  return placeOf(window.location.pathname, window.location.hash);
}

export function useCurrentPlace(): PlaceId | null {
  return useSyncExternalStore(onAddressChange, currentPlace);
}

/** A press the browser should handle itself, such as "open in a new tab". */
function isForBrowser(event: MouseEvent): boolean {
  return (
    event.button !== 0 ||
    event.ctrlKey ||
    event.metaKey ||
    event.shiftKey ||
    event.altKey
  );
}

export function follow(event: MouseEvent, address: string): void {
  if (isForBrowser(event)) {
    return;
  }
  event.preventDefault();
  // Search opens over the screen. Its own address is for all of the results.
  if (address === SEARCH.address) {
    showSearch();
    return;
  }
  const { pathname, hash } = window.location;
  if (`${pathname}${hash}` !== address) {
    goTo(address, null);
  }
}
