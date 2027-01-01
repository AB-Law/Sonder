/** The schedule of one day, beside its journal page. */
import { format } from "../../shared/dates";
import { EntryLine } from "./EntryLine";
import { TimeGrid } from "./TimeGrid";
import type { Calendar } from "./useCalendar";
import type { EntryForm } from "./useEntryForm";

interface Props {
  day: string;
  now: { day: string; hour: number };
  calendar: Calendar;
  form: EntryForm;
}

export function SchedulePanel({ day, now, calendar, form }: Props) {
  const entries = calendar.entries.filter((entry) => entry.day === day);
  const allDay = entries.filter((entry) => !entry.starts);
  const name = format(day, { weekday: "long", day: "numeric", month: "long" });
  return (
    <aside className="schedule" aria-label="Schedule">
      <div className="schedule-head">
        <h2>Schedule</h2>
        <button
          type="button"
          className="note-tool"
          aria-label={`Add to ${name}`}
          onClick={() => {
            form.add(day);
          }}
        >
          + Add
        </button>
      </div>
      {allDay.map((entry) => (
        <button
          key={entry.id}
          type="button"
          className="entry-button"
          onClick={() => {
            form.edit(entry);
          }}
        >
          <EntryLine entry={entry} />
        </button>
      ))}
      <TimeGrid
        days={[day]}
        entries={entries}
        now={now}
        onAdd={form.add}
        onEdit={form.edit}
      />
    </aside>
  );
}
