/** Where entries sit on an hour grid. */
import type { Entry } from "./scheduleApi";

/** "09:30:00" is 9.5 hours into the day. */
export function hoursOf(time: string): number {
  const [hours, minutes] = time.split(":").map(Number);
  return (hours ?? 0) + (minutes ?? 0) / 60;
}

/** 9 is "09:00". */
export function clock(hours: number): string {
  const whole = Math.floor(hours);
  const minutes = Math.round((hours - whole) * 60);
  const two = (value: number) => String(value).padStart(2, "0");
  return `${two(whole)}:${two(minutes)}`;
}

/** "09:00 to 11:00", or "All day". */
export function when(entry: Entry): string {
  if (!entry.starts || !entry.ends) {
    return "All day";
  }
  return `${entry.starts.slice(0, 5)} to ${entry.ends.slice(0, 5)}`;
}

export interface Placed {
  entry: Entry;
  from: number;
  to: number;
  /** Which of the side-by-side places it takes, and how many there are. */
  lane: number;
  lanes: number;
}

/** Timed entries, given places so that none covers another. */
export function place(entries: Entry[]): Placed[] {
  const timed = entries
    .flatMap((entry) =>
      entry.starts && entry.ends
        ? [{ entry, from: hoursOf(entry.starts), to: hoursOf(entry.ends) }]
        : [],
    )
    .sort((a, b) => a.from - b.from || b.to - a.to);
  const placed: Placed[] = [];
  let group: Placed[] = [];
  let ends: number[] = [];
  const close = () => {
    for (const item of group) {
      item.lanes = ends.length;
    }
    group = [];
    ends = [];
  };
  for (const item of timed) {
    if (group.length > 0 && item.from >= Math.max(...ends)) {
      close();
    }
    const free = ends.findIndex((end) => end <= item.from);
    const lane = free === -1 ? ends.length : free;
    ends[lane] = item.to;
    const next = { ...item, lane, lanes: 1 };
    group.push(next);
    placed.push(next);
  }
  close();
  return placed;
}

/** 07:00 to 21:00, stretched to hold every entry. */
export function hoursShown(entries: Entry[]): number[] {
  const placed = place(entries);
  const first = Math.floor(Math.min(7, ...placed.map(({ from }) => from)));
  const last = Math.ceil(Math.max(21, ...placed.map(({ to }) => to)));
  return Array.from({ length: last - first }, (_, index) => first + index);
}
