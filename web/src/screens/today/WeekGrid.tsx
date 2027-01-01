/** A week on a computer: seven columns, with hours when the schedule is on. */
import { format, weekOf } from "../../shared/dates";
import { openDay } from "../../shared/todayAddress";
import { dayName } from "./dayName";
import { TimeGrid } from "./TimeGrid";
import type { Calendar } from "./useCalendar";
import type { EntryForm } from "./useEntryForm";

interface Props {
  day: string;
  now: { day: string; hour: number };
  calendar: Calendar;
  form: EntryForm;
}

function Head({ each, now, calendar }: Props & { each: string }) {
  const line = calendar.lines.get(each);
  return (
    <button
      type="button"
      className="week-head"
      aria-label={dayName(each, line !== undefined, 0)}
      aria-current={each === now.day ? "date" : undefined}
      onClick={() => {
        openDay(each);
      }}
    >
      <span>{format(each, { weekday: "short" })}</span>
      <strong>{format(each, { day: "numeric" })}</strong>
      {line !== undefined && <span className="journal-line">{line}</span>}
    </button>
  );
}

function AllDay({ each, calendar, form }: Props & { each: string }) {
  const name = format(each, { weekday: "long", day: "numeric" });
  return (
    <div className="week-all-day">
      {calendar.entries
        .filter((entry) => entry.day === each && !entry.starts)
        .map((entry) => (
          <button
            key={entry.id}
            type="button"
            className="entry-button"
            aria-label={`${entry.title}, all day`}
            onClick={() => {
              form.edit(entry);
            }}
          >
            <span className="entry-line">{entry.title}</span>
          </button>
        ))}
      <button
        type="button"
        className="week-add"
        aria-label={`Add to ${name}`}
        onClick={() => {
          form.add(each);
        }}
      >
        +
      </button>
    </div>
  );
}

export function WeekGrid(props: Props) {
  const days = weekOf(props.day);
  const { calendar, form, now } = props;
  return (
    <div className="week-grid">
      <div className="week-row">
        <span />
        {days.map((each) => (
          <Head key={each} {...props} each={each} />
        ))}
      </div>
      {calendar.shown && (
        <>
          <div className="week-row">
            <span className="week-label">All day</span>
            {days.map((each) => (
              <AllDay key={each} {...props} each={each} />
            ))}
          </div>
          <TimeGrid
            days={days}
            entries={calendar.entries}
            now={now}
            onAdd={form.add}
            onEdit={form.edit}
          />
        </>
      )}
    </div>
  );
}
