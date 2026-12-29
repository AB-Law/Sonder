/** The review queue's address, /#review. */
import { useSyncExternalStore } from "react";

import { onAddressChange } from "./noteAddress";

export const REVIEW_ADDRESS = "#review";

function isReview(): boolean {
  return window.location.hash === REVIEW_ADDRESS;
}

export function useReviewRequested(): boolean {
  return useSyncExternalStore(onAddressChange, isReview);
}
