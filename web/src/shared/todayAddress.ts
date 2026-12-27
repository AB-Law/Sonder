/**
 * The daily page has an address, /today or /today/2026-12-20, so a reload shows
 * the same day and the browser's Back button moves between days.
 */
import { useSyncExternalStore } from "react";

import { goTo, onAddressChange } from "./noteAddress";

const DAY_PATH = /^\/today(?:\/(\d{4}-\d{2}-\d{2}))?$/;

export function openToday(): void {
  goTo("/today", null);
}

export function openDay(day: string): void {
  goTo(`/today/${day}`, null);
}

function currentPath(): string {
  return window.location.pathname;
}

/** A date such as 2026-02-30 is shaped right but does not exist. */
function isDay(text: string): boolean {
  const moment = new Date(`${text}T00:00:00Z`);
  return (
    !Number.isNaN(moment.getTime()) && moment.toISOString().startsWith(text)
  );
}

/** "today", a date, or null when the address is not a daily page. */
export function useDayAddress(): string | null {
  const match = DAY_PATH.exec(
    useSyncExternalStore(onAddressChange, currentPath),
  );
  if (match === null) {
    return null;
  }
  const day = match[1];
  return day !== undefined && isDay(day) ? day : "today";
}
