import { useRef, useState } from "react";

import { format } from "../../shared/dates";
import { Month } from "./Month";

interface Props {
  day: string;
  today: string;
  changed: ReadonlyMap<string, boolean>;
}

/** The button naming the month, and the calendar under it. */
export function DayPicker({ day, today, changed }: Props) {
  const [open, setOpen] = useState(false);
  const button = useRef<HTMLButtonElement>(null);
  const close = () => {
    setOpen(false);
    button.current?.focus();
  };

  return (
    <div
      className="picker"
      onKeyDown={(event) => {
        if (open && event.key === "Escape") {
          close();
        }
      }}
      // Leaving the calendar, by Tab or by pressing elsewhere, closes it.
      onBlur={(event) => {
        if (
          event.relatedTarget !== null &&
          !event.currentTarget.contains(event.relatedTarget)
        ) {
          setOpen(false);
        }
      }}
    >
      <button
        ref={button}
        type="button"
        className="note-tool"
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-label={`Pick a day, ${format(day, { month: "long" })}`}
        onClick={() => {
          setOpen(!open);
        }}
      >
        {format(day, { month: "long" })}
      </button>
      {open && (
        <Month day={day} today={today} changed={changed} onClose={close} />
      )}
    </div>
  );
}
