/** The lines of words under each row of Home. */
import type { RecentWork, UnfinishedIdea } from "../../api/client";
import { addDays, format, title } from "../../shared/dates";

const DAY_LENGTH = 24 * 60 * 60 * 1000;

export interface Calendar {
  /** Today's date in the writer's time zone. */
  today: string;
  timeZone: string;
}

/** "today", "yesterday", "27 December", or with the year if not this one. */
function shortDay(when: string, { today, timeZone }: Calendar): string {
  // en-CA writes dates as year-month-day.
  const day = new Intl.DateTimeFormat("en-CA", { timeZone }).format(
    new Date(when),
  );
  if (day === today) {
    return "today";
  }
  if (day === addDays(today, -1)) {
    return "yesterday";
  }
  const otherYear = day.slice(0, 4) !== today.slice(0, 4);
  return format(day, {
    day: "numeric",
    month: "long",
    ...(otherYear && { year: "numeric" }),
  });
}

/** A journal page is named by its day; any other note by its first line. */
export function recentName(work: RecentWork, { today }: Calendar): string {
  return work.journal_day ? title(work.journal_day, today) : work.name;
}

/** Such as "Idea · yesterday" or "The Glass River · 27 December". */
export function recentLine(work: RecentWork, calendar: Calendar): string {
  const from = work.journal_day
    ? "Journal"
    : (work.space_name ?? work.type_name);
  return [from, shortDay(work.edited_at, calendar)].filter(Boolean).join(" · ");
}

function counted(count: number, unit: string): string {
  return `${String(count)} ${unit}${count === 1 ? "" : "s"}`;
}

/** Why the idea is listed. */
export function unfinishedReason(
  idea: UnfinishedIdea,
  now = Date.now(),
): string {
  const days = Math.floor((now - Date.parse(idea.since)) / DAY_LENGTH);
  if (idea.kind === "inbox") {
    return `In your Inbox for ${counted(days, "day")}`;
  }
  const weeks = counted(Math.floor(days / 7), "week");
  const where = idea.space_name ? ` in ${idea.space_name}` : "";
  return `Draft${where}, not touched for ${weeks}`;
}
