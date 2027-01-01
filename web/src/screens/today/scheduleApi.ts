/** The schedule calls, and how each written journal page begins. */
import {
  dailyPagesPreviews,
  scheduleBetween,
  schedulePut,
  scheduleRemove,
  scheduleShow,
  type Entry,
  type EntryDetails,
} from "../../api/client";

export type { Entry, EntryDetails };

export interface Days {
  shown: boolean;
  entries: Entry[];
  /** The first words of each day that has writing. */
  lines: ReadonlyMap<string, string>;
}

/** Null when the schedule could not be read. */
export async function readDays(
  first: string,
  last: string,
): Promise<Days | null> {
  const query = { first, last };
  const [schedule, previews] = await Promise.all([
    scheduleBetween({ query }),
    dailyPagesPreviews({ query }),
  ]);
  if (!schedule.data) {
    return null;
  }
  const found = previews.data?.days ?? [];
  return {
    shown: schedule.data.shown,
    entries: schedule.data.entries,
    lines: new Map(found.map(({ day, line }) => [day, line])),
  };
}

export async function showSchedule(shown: boolean): Promise<boolean> {
  const { response } = await scheduleShow({ body: { shown } });
  return response?.ok === true;
}

export async function saveEntry(
  id: string,
  details: EntryDetails,
): Promise<boolean> {
  const { data } = await schedulePut({
    path: { entry_id: id },
    body: details,
  });
  return data !== undefined;
}

export async function removeEntry(id: string): Promise<boolean> {
  const { response } = await scheduleRemove({ path: { entry_id: id } });
  // Already gone counts as removed.
  return response?.ok === true || response?.status === 404;
}
