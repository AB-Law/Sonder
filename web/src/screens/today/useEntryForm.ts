import { useState } from "react";

import { clock } from "./entryTimes";
import type { Entry } from "./scheduleApi";

export interface Draft {
  id: string;
  /** False for one that is not stored yet. */
  stored: boolean;
  day: string;
  allDay: boolean;
  starts: string;
  ends: string;
  title: string;
}

function newDraft(day: string, hour: number): Draft {
  return {
    id: crypto.randomUUID(),
    stored: false,
    day,
    allDay: false,
    starts: clock(hour),
    ends: clock(hour + 1),
    title: "",
  };
}

function draftOf(entry: Entry): Draft {
  return {
    id: entry.id,
    stored: true,
    day: entry.day,
    allDay: !entry.starts,
    starts: entry.starts?.slice(0, 5) ?? "09:00",
    ends: entry.ends?.slice(0, 5) ?? "10:00",
    title: entry.title,
  };
}

/** Which entry the form is open for, if any. */
export function useEntryForm() {
  const [draft, setDraft] = useState<Draft | null>(null);
  return {
    draft,
    add: (day: string, hour = 9) => {
      setDraft(newDraft(day, hour));
    },
    edit: (entry: Entry) => {
      setDraft(draftOf(entry));
    },
    close: () => {
      setDraft(null);
    },
  };
}

export type EntryForm = ReturnType<typeof useEntryForm>;
