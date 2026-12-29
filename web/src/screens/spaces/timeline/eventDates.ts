/**
 * An event's date as it is typed and shown ("14 October 1912", "October 1912"
 * or "1912") and as it is stored ("1912-10-14", "1912-10" or "1912").
 */
const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

const STORED_SHAPE = /^\d{4}(?:-\d{2}(?:-\d{2})?)?$/;
const WRITTEN = /^(?:(?:(\d{1,2}) +)?([a-z]{3,}) +)?(\d{1,4})$/i;

function padded(value: number, width: number): string {
  return String(value).padStart(width, "0");
}

/** Whether this day is in the calendar: there is no 30th of February. */
function real(year: number, month: number, day: number): boolean {
  const date = new Date(0);
  date.setUTCFullYear(year, month - 1, day);
  return (
    year >= 1 && date.getUTCMonth() === month - 1 && date.getUTCDate() === day
  );
}

function monthNumber(name: string): number {
  const typed = name.toLowerCase();
  const found = MONTHS.findIndex((month) =>
    month.toLowerCase().startsWith(typed),
  );
  return found + 1;
}

function fromWords(text: string): string | null {
  const [, day, name, year] = WRITTEN.exec(text) ?? [];
  const month = name === undefined ? undefined : monthNumber(name);
  const known = real(Number(year), month ?? 1, Number(day ?? 1));
  if (year === undefined || !known) {
    return null;
  }
  const rest = [month, day].filter((part) => part !== undefined);
  return [
    padded(Number(year), 4),
    ...rest.map((part) => padded(Number(part), 2)),
  ].join("-");
}

/** The stored form of what was typed, or null if it is not a real date. */
export function readDate(typed: string): string | null {
  const text = typed.trim();
  if (!STORED_SHAPE.test(text)) {
    return fromWords(text);
  }
  const [year, month = 1, day = 1] = text.split("-").map(Number);
  return year !== undefined && real(year, month, day) ? text : null;
}

export function writtenDate(stored: string): string {
  const [year, month, day] = stored.split("-").map(Number);
  const name = month === undefined ? undefined : MONTHS[month - 1];
  return [day, name, year].filter((part) => part !== undefined).join(" ");
}
