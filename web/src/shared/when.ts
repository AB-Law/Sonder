/** When a version was saved, such as "Today, 6:52 pm". */
export function when(savedAt: string, now = new Date()): string {
  const saved = new Date(savedAt);
  const time = saved.toLocaleTimeString("en-GB", {
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  });
  if (saved.toDateString() === now.toDateString()) {
    return `Today, ${time}`;
  }
  const day = saved.toLocaleDateString("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "long",
    year: saved.getFullYear() === now.getFullYear() ? undefined : "numeric",
  });
  return `${day}, ${time}`;
}
