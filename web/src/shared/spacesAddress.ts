/** The address of the list of spaces, /#spaces. */
import { useSyncExternalStore } from "react";

import { onAddressChange } from "./noteAddress";

export const SPACES_ADDRESS = "#spaces";

function isSpaces(): boolean {
  return window.location.hash === SPACES_ADDRESS;
}

export function useSpacesRequested(): boolean {
  return useSyncExternalStore(onAddressChange, isSpaces);
}
