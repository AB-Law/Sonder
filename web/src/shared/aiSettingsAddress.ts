/** The address of the AI settings, /#preferences/ai. */
import { useSyncExternalStore } from "react";

import { onAddressChange } from "./noteAddress";

export const AI_SETTINGS_ADDRESS = "#preferences/ai";

function isAiSettings(): boolean {
  return window.location.hash === AI_SETTINGS_ADDRESS;
}

export function useAiSettingsRequested(): boolean {
  return useSyncExternalStore(onAddressChange, isAiSettings);
}
