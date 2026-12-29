/** How the "Me" page puts dates and notes into words. */
import type { Connection, Source } from "./meApi";

function dayAndMonth(date: Date, now: Date): string {
  return date.toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: date.getFullYear() === now.getFullYear() ? undefined : "numeric",
  });
}

/** Such as "today", "yesterday" or "22 December". */
function foundOn(found: string, now: Date): string {
  const date = new Date(found);
  const yesterday = new Date(now);
  yesterday.setDate(now.getDate() - 1);
  if (date.toDateString() === now.toDateString()) {
    return "today";
  }
  return date.toDateString() === yesterday.toDateString()
    ? "yesterday"
    : dayAndMonth(date, now);
}

/** Such as "Kept · found 18 December · 2 notes". */
export function aboutConnection(
  { state, found_at, notes }: Connection,
  now = new Date(),
): string {
  const found = foundOn(found_at, now);
  const when = state === "kept" ? `Kept · found ${found}` : `Found ${found}`;
  return `${when} · ${String(notes.length)} notes`;
}

/** Such as "Idea · 3 December" or "Journal · Private". */
export function aboutSource(
  source: Source | undefined,
  now = new Date(),
): string {
  if (!source) {
    return "";
  }
  if (source.kind !== "note") {
    return source.kind === "journal" ? "Journal · Private" : "Inbox · Private";
  }
  const type = source.type_name ?? "No type";
  return `${type} · ${dayAndMonth(new Date(source.edited_at), now)}`;
}
