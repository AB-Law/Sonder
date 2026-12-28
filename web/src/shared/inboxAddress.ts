/**
 * The Inbox's address, /#inbox, and the word that a thought was captured, so an
 * open Inbox can show it.
 */
import { useEffect, useSyncExternalStore } from "react";

import { onAddressChange } from "./noteAddress";

export const INBOX_ADDRESS = "#inbox";

const CAPTURED = "sonder:captured";

function isInbox(): boolean {
  return window.location.hash === INBOX_ADDRESS;
}

export function useInboxRequested(): boolean {
  return useSyncExternalStore(onAddressChange, isInbox);
}

export function announceCaptured(): void {
  window.dispatchEvent(new Event(CAPTURED));
}

/** `onCaptured` must keep its identity between renders. */
export function useOnCaptured(onCaptured: () => void): void {
  useEffect(() => {
    window.addEventListener(CAPTURED, onCaptured);
    return () => {
      window.removeEventListener(CAPTURED, onCaptured);
    };
  }, [onCaptured]);
}
