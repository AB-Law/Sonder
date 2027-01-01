/**
 * The daily page has an address, /today or /today/2026-12-20, and its week and
 * month are /today/week/... and /today/month/..., so a reload shows the same
 * days and the browser's Back button moves between them.
 */
import { useSyncExternalStore } from "react";

import { goTo, onAddressChange } from "./noteAddress";

const DAY_PATH = /^\/today(?:\/(week|month))?(?:\/(\d{4}-\d{2}-\d{2}))?$/;

export type CalendarView = "day" | "week" | "month";

export function openToday(): void {
  goTo("/today", null);
}

export function openDay(day: string): void {
  goTo(`/today/${day}`, null);
}

export function openView(view: CalendarView, day: string): void {
  goTo(view === "day" ? `/today/${day}` : `/today/${view}/${day}`, null);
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
  const day = match[2];
  return day !== undefined && isDay(day) ? day : "today";
}

function viewOf(path: string): CalendarView {
  const view = DAY_PATH.exec(path)?.[1];
  return view === "week" || view === "month" ? view : "day";
}

/** Which calendar view the address asks for. */
export function useCalendarView(): CalendarView {
  return viewOf(useSyncExternalStore(onAddressChange, currentPath));
}
