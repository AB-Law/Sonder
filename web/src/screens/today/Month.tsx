/** The calendar that the date button opens, one month at a time. */
import { useEffect, useRef, useState } from "react";

import { openDay } from "../../shared/todayAddress";
import {
  addMonths,
  daysOfMonth,
  format,
  gapsBefore,
  monthOf,
  title,
} from "../../shared/dates";
import { DayButton } from "./DayButton";
import { useWritten } from "./useWritten";

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

interface Props {
  day: string;
  today: string;
  changed: ReadonlyMap<string, boolean>;
  onClose: () => void;
}

function Heading({
  month,
  latest,
  onTurn,
}: {
  month: string;
  latest: boolean;
  onTurn: (months: number) => void;
}) {
  return (
    <div className="month-head">
      <button
        type="button"
        className="note-tool"
        aria-label="Previous month"
        onClick={() => {
          onTurn(-1);
        }}
      >
        ‹
      </button>
      <strong aria-live="polite">
        {format(month, { month: "long", year: "numeric" })}
      </strong>
      <button
        type="button"
        className="note-tool"
        aria-label="Next month"
        disabled={latest}
        onClick={() => {
          onTurn(1);
        }}
      >
        ›
      </button>
    </div>
  );
}

export function Month({ day, today, changed, onClose }: Props) {
  const [month, setMonth] = useState(() => monthOf(day));
  const days = daysOfMonth(month);
  const written = useWritten([month, days.at(-1) ?? month], day, changed);
  const calendar = useRef<HTMLDivElement>(null);
  useEffect(() => {
    calendar.current
      ?.querySelector<HTMLButtonElement>('[aria-current="date"]')
      ?.focus();
  }, []);

  return (
    <div ref={calendar} className="month" role="dialog" aria-label="Pick a day">
      <Heading
        month={month}
        latest={month >= monthOf(today)}
        onTurn={(months) => {
          setMonth(addMonths(month, months));
        }}
      />
      {WEEKDAYS.map((name) => (
        <abbr key={name} title={name} aria-hidden="true">
          {name[0]}
        </abbr>
      ))}
      {Array.from({ length: gapsBefore(month) }, (_, index) => (
        <span key={index} />
      ))}
      {days.map((each) => (
        <DayButton
          key={each}
          name={title(each, today)}
          written={written(each)}
          chosen={each === day}
          ahead={each > today}
          onOpen={() => {
            openDay(each);
            onClose();
          }}
        >
          {format(each, { day: "numeric" })}
        </DayButton>
      ))}
    </div>
  );
}
