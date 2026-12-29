/** Where everything is read again, /#preferences/ai/rebuild. */
import { useSyncExternalStore } from "react";

import { onAddressChange } from "./noteAddress";

export const REBUILD_ADDRESS = "#preferences/ai/rebuild";

function isRebuild(): boolean {
  return window.location.hash === REBUILD_ADDRESS;
}

export function useRebuildRequested(): boolean {
  return useSyncExternalStore(onAddressChange, isRebuild);
}
