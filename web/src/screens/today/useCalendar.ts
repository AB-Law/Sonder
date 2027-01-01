import { useCallback, useEffect, useState } from "react";

import { savesDone } from "../../shared/pendingSaves";
import {
  readDays,
  removeEntry,
  saveEntry,
  showSchedule,
  type Days,
  type EntryDetails,
} from "./scheduleApi";

interface Read {
  first: string;
  last: string;
  /** Null when it did not load. */
  days: Days | null;
}

const NOTHING = { entries: [], lines: new Map<string, string>() };

/** The schedule and journal lines from first to last, and changing them. */
export function useCalendar([first, last]: readonly [string, string]) {
  const [read, setRead] = useState<Read | null>(null);
  const [shown, setShown] = useState(false);
  const [version, setVersion] = useState(0);
  const [toggleFailed, setToggleFailed] = useState(false);

  useEffect(() => {
    let wanted = true;
    // What was just written shows in its day's line.
    void savesDone()
      .then(() => readDays(first, last))
      .then((days) => {
        if (wanted) {
          setRead({ first, last, days });
          setShown((before) => days?.shown ?? before);
        }
      });
    return () => {
      wanted = false;
    };
  }, [first, last, version]);

  const reload = useCallback(() => {
    setVersion((count) => count + 1);
  }, []);
  // What was read for other days is never shown for these.
  const current = read?.first === first && read.last === last ? read : null;

  return {
    ...(current?.days ?? NOTHING),
    shown,
    failed: current?.days === null,
    toggleFailed,
    reload,
    show: async (next: boolean) => {
      setShown(next);
      const stored = await showSchedule(next);
      setToggleFailed(!stored);
      if (stored) {
        reload();
      } else {
        setShown(!next);
      }
    },
    save: async (id: string, details: EntryDetails) => {
      const stored = await saveEntry(id, details);
      if (stored) {
        reload();
      }
      return stored;
    },
    remove: async (id: string) => {
      const removed = await removeEntry(id);
      if (removed) {
        reload();
      }
      return removed;
    },
  };
}

export type Calendar = ReturnType<typeof useCalendar>;
