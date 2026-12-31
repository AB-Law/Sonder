/** The assistant's address, /#assistant. Questions are never put in it. */
import { useSyncExternalStore } from "react";

import { onAddressChange } from "./noteAddress";

export const ASSISTANT_ADDRESS = "#assistant";

function isAssistant(): boolean {
  return window.location.hash === ASSISTANT_ADDRESS;
}

export function useAssistantRequested(): boolean {
  return useSyncExternalStore(onAddressChange, isAssistant);
}
