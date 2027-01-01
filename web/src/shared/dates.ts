/**
 * Calendar days as text, such as 2026-12-27. The sums are done in UTC, so no
 * clock change can skip or repeat a day.
 */

function moment(day: string): Date {
  return new Date(`${day}T00:00:00Z`);
}

function asDay(date: Date): string {
  return date.toISOString().slice(0, 10);
}

/** The date on the calendar now, in that time zone. */
export function todayIn(timeZone: string): string {
  // en-CA writes dates as year-month-day.
  return new Intl.DateTimeFormat("en-CA", { timeZone }).format(new Date());
}

export function addDays(day: string, days: number): string {
  const date = moment(day);
  date.setUTCDate(date.getUTCDate() + days);
  return asDay(date);
}

/** 0 for Monday up to 6 for Sunday. */
function weekday(day: string): number {
  return (moment(day).getUTCDay() + 6) % 7;
}

/** Monday to Sunday of the week the day is in. */
export function weekOf(day: string): string[] {
  const monday = addDays(day, -weekday(day));
  return Array.from({ length: 7 }, (_, index) => addDays(monday, index));
}

/** A month is written as its first day. */
export function monthOf(day: string): string {
  return `${day.slice(0, 7)}-01`;
}

export function addMonths(month: string, months: number): string {
  const date = moment(month);
  date.setUTCMonth(date.getUTCMonth() + months);
  return asDay(date);
}

export function daysOfMonth(month: string): string[] {
  const next = addMonths(month, 1);
  const days: string[] = [];
  for (let day = month; day < next; day = addDays(day, 1)) {
    days.push(day);
  }
  return days;
}

/** How many empty boxes come before the first of the month. */
export function gapsBefore(month: string): number {
  return weekday(month);
}

export function format(
  day: string,
  options: Intl.DateTimeFormatOptions,
): string {
  return moment(day).toLocaleDateString("en-GB", {
    ...options,
    timeZone: "UTC",
  });
}

/** "Sunday, 27 December", with the year when it is not this one. */
export function title(day: string, today: string): string {
  const otherYear = day.slice(0, 4) !== today.slice(0, 4);
  const weekdayName = format(day, { weekday: "long" });
  const date = format(day, {
    day: "numeric",
    month: "long",
    ...(otherYear && { year: "numeric" }),
  });
  return `${weekdayName}, ${date}`;
}

/** "Sunday, 27 December 2026", for where the day must not be mistaken. */
export function fullTitle(day: string): string {
  return format(day, {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

/** The whole weeks that hold the month, Monday first. */
export function monthGrid(month: string): string[] {
  const days = daysOfMonth(month);
  const first = weekOf(month)[0] ?? month;
  const last = weekOf(days.at(-1) ?? month)[6] ?? month;
  const grid: string[] = [];
  for (let day = first; day <= last; day = addDays(day, 1)) {
    grid.push(day);
  }
  return grid;
}

/** "18 to 24 January", or "28 December to 3 January" across two months. */
export function weekTitle(day: string): string {
  const week = weekOf(day);
  const first = week[0] ?? day;
  const last = week[6] ?? day;
  const end = format(last, { day: "numeric", month: "long" });
  const sameMonth = monthOf(first) === monthOf(last);
  const start = format(first, {
    day: "numeric",
    ...(!sameMonth && { month: "long" }),
  });
  return `${start} to ${end}`;
}

/** The hours gone by today in that time zone, such as 13.5. */
export function hoursIn(timeZone: string): number {
  const [hours, minutes] = new Intl.DateTimeFormat("en-GB", {
    timeZone,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  })
    .format(new Date())
    .split(":")
    .map(Number);
  return (hours ?? 0) + (minutes ?? 0) / 60;
}
