/** Moving through the days, choosing the view, and turning the schedule on. */
import type { ReactNode } from "react";

import {
  addDays,
  addMonths,
  format,
  monthOf,
  weekTitle,
} from "../../shared/dates";
import {
  openToday,
  openView,
  type CalendarView,
} from "../../shared/todayAddress";
import { ScheduleSwitch } from "./ScheduleSwitch";
import type { Calendar } from "./useCalendar";
import { useDayKeys } from "./useDayKeys";

const VIEWS: readonly (readonly [CalendarView, string])[] = [
  ["day", "Day"],
  ["week", "Week"],
  ["month", "Month"],
];

const STEPS: Record<CalendarView, (day: string, by: number) => string> = {
  day: (day, by) => addDays(day, by),
  week: (day, by) => addDays(day, 7 * by),
  month: (day, by) => addMonths(monthOf(day), by),
};

interface Props {
  view: CalendarView;
  day: string;
  calendar: Calendar;
  /** What the view adds at the end, such as the journal's buttons. */
  children?: ReactNode;
}

function Arrows({ view, day }: { view: CalendarView; day: string }) {
  const move = (by: number) => () => {
    openView(view, STEPS[view](day, by));
  };
  useDayKeys(move(-1), move(1));
  return (
    <>
      <button
        type="button"
        className="note-tool"
        aria-label={`Previous ${view}`}
        title={`Previous ${view} ([)`}
        onClick={move(-1)}
      >
        ‹
      </button>
      <button
        type="button"
        className="note-tool"
        aria-label={`Next ${view}`}
        title={`Next ${view} (])`}
        onClick={move(1)}
      >
        ›
      </button>
    </>
  );
}

function Title({ view, day }: { view: CalendarView; day: string }) {
  const month = format(day, { month: "long", year: "numeric" });
  // The day view has the date as its heading, over the journal.
  if (view === "day") {
    return <p className="calendar-title">{month}</p>;
  }
  return (
    <h1 className="calendar-title">
      {view === "week" ? weekTitle(day) : month}
    </h1>
  );
}

export function CalendarBar({ view, day, calendar, children }: Props) {
  return (
    <header className="note-head day-head">
      <Arrows view={view} day={day} />
      <Title view={view} day={day} />
      <button
        type="button"
        className="note-tool"
        aria-label="Go to today"
        onClick={openToday}
      >
        Today
      </button>
      <div className="view-switch" role="group" aria-label="View">
        {VIEWS.map(([each, name]) => (
          <button
            key={each}
            type="button"
            className="note-tool"
            aria-pressed={each === view}
            onClick={() => {
              openView(each, day);
            }}
          >
            {name}
          </button>
        ))}
      </div>
      <ScheduleSwitch calendar={calendar} />
      {children}
    </header>
  );
}
