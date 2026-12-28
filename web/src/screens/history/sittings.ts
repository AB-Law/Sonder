/**
 * A note is saved every few seconds while you type, so the list shows one entry
 * for each sitting, with its earlier saves tucked under it.
 */
import type { VersionSummary } from "./historyApi";

export const SITTING_GAP_MS = 10 * 60 * 1000;

export interface Sitting {
  /** The text as the sitting left it. */
  last: VersionSummary;
  /** Newest first. */
  earlier: VersionSummary[];
}

function startsAnother(
  newer: VersionSummary,
  older: VersionSummary,
  kept: ReadonlySet<string>,
): boolean {
  const gap = Date.parse(newer.created_at) - Date.parse(older.created_at);
  // A text that the next one was not written from must stay in sight.
  return (
    gap > SITTING_GAP_MS || newer.based_on_id !== older.id || kept.has(older.id)
  );
}

/** `versions` are newest first. `kept` are IDs that get an entry of their own. */
export function sittings(
  versions: VersionSummary[],
  kept: ReadonlySet<string>,
): Sitting[] {
  const found: Sitting[] = [];
  let newer: VersionSummary | undefined;
  for (const version of versions) {
    const open = found.at(-1);
    if (open && newer && !startsAnother(newer, version, kept)) {
      open.earlier.push(version);
    } else {
      found.push({ last: version, earlier: [] });
    }
    newer = version;
  }
  return found;
}
