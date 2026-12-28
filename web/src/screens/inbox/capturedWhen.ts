/** When a thought was captured, such as "Today, 6:12 pm" or "Tuesday". */
const DAY_MS = 24 * 3600 * 1000;

function midnight(moment: Date): number {
  return new Date(moment).setHours(0, 0, 0, 0);
}

export function capturedWhen(when: string, now = new Date()): string {
  const then = new Date(when);
  // Rounded, because a day is not 24 hours when the clocks change.
  const days = Math.round((midnight(now) - midnight(then)) / DAY_MS);
  if (days <= 0) {
    const time = then.toLocaleTimeString("en-GB", {
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
    });
    return `Today, ${time}`;
  }
  if (days === 1) {
    return "Yesterday";
  }
  if (days < 7) {
    return then.toLocaleDateString("en-GB", { weekday: "long" });
  }
  return then.toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}
