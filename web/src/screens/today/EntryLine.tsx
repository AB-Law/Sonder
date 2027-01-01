import type { Entry } from "./scheduleApi";

/** One entry on one line: when it starts, and its title. */
export function EntryLine({ entry }: { entry: Entry }) {
  return (
    <span className="entry-line">
      <span>{entry.starts ? entry.starts.slice(0, 5) : "All day"}</span>{" "}
      {entry.title}
    </span>
  );
}
