/** Turns the schedule on and off. On a phone it is under a "more" button. */
import { useState } from "react";

import { useMediaQuery } from "../../shared/useMediaQuery";
import type { Calendar } from "./useCalendar";

export function ScheduleSwitch({ calendar }: { calendar: Calendar }) {
  const phone = useMediaQuery("(max-width: 720px)");
  const [open, setOpen] = useState(false);
  const toggle = (
    <button
      type="button"
      className="note-tool schedule-switch"
      aria-pressed={calendar.shown}
      onClick={() => {
        setOpen(false);
        void calendar.show(!calendar.shown);
      }}
    >
      Schedule: {calendar.shown ? "On" : "Off"}
    </button>
  );
  if (!phone) {
    return toggle;
  }
  return (
    <div className="calendar-more">
      <button
        type="button"
        className="note-tool"
        aria-label="Calendar options"
        aria-expanded={open}
        onClick={() => {
          setOpen(!open);
        }}
      >
        ⋯
      </button>
      {open && <div className="calendar-sheet">{toggle}</div>}
    </div>
  );
}
