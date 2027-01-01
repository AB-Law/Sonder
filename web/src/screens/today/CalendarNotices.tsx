import type { Calendar } from "./useCalendar";

/** What went wrong with the schedule, if anything. */
export function CalendarNotices({ calendar }: { calendar: Calendar }) {
  return (
    <>
      {calendar.failed && (
        <p role="alert" className="note-banner">
          The calendar did not load.{" "}
          <button type="button" className="underline" onClick={calendar.reload}>
            Try again
          </button>
        </p>
      )}
      {calendar.toggleFailed && (
        <p role="alert" className="note-banner">
          The schedule setting was not saved. Try again.
        </p>
      )}
    </>
  );
}
