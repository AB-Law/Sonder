/** The filters as they are chosen, and as the API takes them. */
export type When = "" | "week" | "month" | "range";

export interface Filters {
  /** A note type's ID, or "" for any. */
  type: string;
  when: When;
  /** Days as a date box gives them, such as 2026-12-31, or "". */
  from: string;
  to: string;
}

export const NO_FILTERS: Filters = { type: "", when: "", from: "", to: "" };

const WHENS = ["", "week", "month", "range"] as const;
const DAYS_BACK = { week: 7, month: 31 } as const;

export function toWhen(value: string): When {
  return WHENS.find((when) => when === value) ?? "";
}

/** The start of a day where the browser is, moved by a number of days. */
function startOfDay(day: Date, shift: number): string {
  return new Date(
    day.getFullYear(),
    day.getMonth(),
    day.getDate() + shift,
  ).toISOString();
}

function picked(value: string, shift: number): string | null {
  // Without a time, a date would be read as midnight in London.
  const day = new Date(`${value}T00:00`);
  return Number.isNaN(day.getTime()) ? null : startOfDay(day, shift);
}

/** When the notes must have been created. The end does not count. */
export function createdBetween({ when, from, to }: Filters, now: Date) {
  if (when === "range") {
    return { created_from: picked(from, 0), created_before: picked(to, 1) };
  }
  const created_from =
    when === "" ? null : startOfDay(now, 1 - DAYS_BACK[when]);
  return { created_from, created_before: null };
}
