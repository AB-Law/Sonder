/** A week on a phone: one row for each day. */
import { format, weekOf } from "../../shared/dates";
import { openDay } from "../../shared/todayAddress";
import { dayName } from "./dayName";
import { EntryLine } from "./EntryLine";
import type { Calendar } from "./useCalendar";

interface Props {
  day: string;
  today: string;
  calendar: Calendar;
}

function Row({ each, today, calendar }: Props & { each: string }) {
  const line = calendar.lines.get(each);
  const entries = calendar.shown
    ? calendar.entries.filter((entry) => entry.day === each)
    : [];
  return (
    <li>
      <button
        type="button"
        className="week-item"
        aria-label={dayName(each, line !== undefined, entries.length)}
        aria-current={each === today ? "date" : undefined}
        onClick={() => {
          openDay(each);
        }}
      >
        <span className="week-item-day">
          {format(each, { weekday: "short" })}
          <strong>{format(each, { day: "numeric" })}</strong>
        </span>
        <span className="week-item-body">
          {line !== undefined && <span className="journal-line">{line}</span>}
          {entries.map((entry) => (
            <EntryLine key={entry.id} entry={entry} />
          ))}
        </span>
      </button>
    </li>
  );
}

export function WeekList(props: Props) {
  return (
    <ul className="week-list">
      {weekOf(props.day).map((each) => (
        <Row key={each} {...props} each={each} />
      ))}
    </ul>
  );
}
