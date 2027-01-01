import { format } from "../../shared/dates";

/** A day as a button is named: its date, and what it holds. */
export function dayName(
  day: string,
  written: boolean,
  entries: number,
): string {
  const parts = [
    format(day, { weekday: "long", day: "numeric", month: "long" }),
  ];
  if (written) {
    parts.push("has writing");
  }
  if (entries > 0) {
    parts.push(`${String(entries)} ${entries === 1 ? "entry" : "entries"}`);
  }
  return parts.join(", ");
}
