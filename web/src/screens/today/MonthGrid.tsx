/** A month on a computer: each day shows how it begins and what is planned. */
import { format, monthGrid, monthOf, weekOf } from "../../shared/dates";
import { openDay } from "../../shared/todayAddress";
import { dayName } from "./dayName";
import { EntryLine } from "./EntryLine";
import type { Calendar } from "./useCalendar";

const ENTRIES_SHOWN = 2;

interface Props {
  day: string;
  today: string;
  calendar: Calendar;
}

function Cell({ each, day, today, calendar }: Props & { each: string }) {
  const line = calendar.lines.get(each);
  const entries = calendar.shown
    ? calendar.entries.filter((entry) => entry.day === each)
    : [];
  const more = entries.length - ENTRIES_SHOWN;
  const outside = monthOf(each) !== monthOf(day);
  return (
    <button
      type="button"
      className={outside ? "month-day outside" : "month-day"}
      aria-label={dayName(each, line !== undefined, entries.length)}
      aria-current={each === today ? "date" : undefined}
      onClick={() => {
        openDay(each);
      }}
    >
      <strong>{format(each, { day: "numeric" })}</strong>
      {line !== undefined && <span className="journal-line">{line}</span>}
      {entries.slice(0, ENTRIES_SHOWN).map((entry) => (
        <EntryLine key={entry.id} entry={entry} />
      ))}
      {more > 0 && <span className="month-more">+{more} more</span>}
    </button>
  );
}

export function MonthGrid(props: Props) {
  return (
    <div className="month-grid">
      {weekOf(props.day).map((each) => (
        <span key={each} className="month-weekday" aria-hidden="true">
          {format(each, { weekday: "short" })}
        </span>
      ))}
      {monthGrid(monthOf(props.day)).map((each) => (
        <Cell key={each} {...props} each={each} />
      ))}
    </div>
  );
}
