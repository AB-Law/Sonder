/** How long ago something was, in words such as "3 weeks ago". */
const STEPS: [Intl.RelativeTimeFormatUnit, number][] = [
  ["year", 365 * 24 * 3600],
  ["month", 30 * 24 * 3600],
  ["week", 7 * 24 * 3600],
  ["day", 24 * 3600],
  ["hour", 3600],
  ["minute", 60],
];

const WORDS = new Intl.RelativeTimeFormat("en", { numeric: "auto" });

export function editedWhen(when: string, now = Date.now()): string {
  const seconds = (now - Date.parse(when)) / 1000;
  for (const [unit, length] of STEPS) {
    if (seconds >= length) {
      return WORDS.format(-Math.floor(seconds / length), unit);
    }
  }
  return "just now";
}
