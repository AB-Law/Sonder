/** The addresses of Spaces: the list at /#spaces, one space at /#spaces/<id>. */
import { useSyncExternalStore } from "react";

import { onAddressChange } from "./noteAddress";

export const SPACES_ADDRESS = "#spaces";

function isSpaces(): boolean {
  return window.location.hash === SPACES_ADDRESS;
}

export function useSpacesRequested(): boolean {
  return useSyncExternalStore(onAddressChange, isSpaces);
}

const ONE_SPACE = /^#spaces\/([0-9a-f-]{36})$/;

export function spaceAddress(id: string): string {
  return `${SPACES_ADDRESS}/${id}`;
}

function currentSpace(): string | null {
  return ONE_SPACE.exec(window.location.hash)?.[1] ?? null;
}

/** The space the address names, or null anywhere else. */
export function useSpaceRequested(): string | null {
  return useSyncExternalStore(onAddressChange, currentSpace);
}
