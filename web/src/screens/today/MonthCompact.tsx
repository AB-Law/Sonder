/** A month on a phone: dots, and the chosen day listed under it. */
import { format, monthGrid, monthOf, weekOf } from "../../shared/dates";
import { openDay, openView } from "../../shared/todayAddress";
import { dayName } from "./dayName";
import { EntryLine } from "./EntryLine";
import type { Calendar } from "./useCalendar";

interface Props {
  day: string;
  today: string;
  calendar: Calendar;
}

function entriesOf(calendar: Calendar, day: string) {
  return calendar.shown
    ? calendar.entries.filter((entry) => entry.day === day)
    : [];
}

function Dot({ each, day, today, calendar }: Props & { each: string }) {
  const written = calendar.lines.has(each);
  const planned = entriesOf(calendar, each).length;
  const outside = monthOf(each) !== monthOf(day);
  return (
    <button
      type="button"
      className={outside ? "month-dot outside" : "month-dot"}
      aria-label={dayName(each, written, planned)}
      aria-current={each === today ? "date" : undefined}
      aria-pressed={each === day}
      onClick={() => {
        openView("month", each);
      }}
    >
      {format(each, { day: "numeric" })}
      <span aria-hidden="true">
        {written && <i className="written" />}
        {planned > 0 && <i className="planned" />}
      </span>
    </button>
  );
}

export function MonthCompact(props: Props) {
  const { day, calendar } = props;
  const line = calendar.lines.get(day);
  return (
    <>
      <div className="month-dots">
        {weekOf(day).map((each) => (
          <span key={each} className="month-weekday" aria-hidden="true">
            {format(each, { weekday: "narrow" })}
          </span>
        ))}
        {monthGrid(monthOf(day)).map((each) => (
          <Dot key={each} {...props} each={each} />
        ))}
      </div>
      <section className="month-chosen" aria-label="Chosen day">
        <h2>{format(day, { weekday: "long", day: "numeric" })}</h2>
        {line !== undefined && <p className="journal-line">{line}</p>}
        {entriesOf(calendar, day).map((entry) => (
          <EntryLine key={entry.id} entry={entry} />
        ))}
        <button
          type="button"
          className="note-tool"
          onClick={() => {
            openDay(day);
          }}
        >
          Open this day
        </button>
      </section>
    </>
  );
}
