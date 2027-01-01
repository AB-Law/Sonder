/** The week and the month. */
import { hoursIn, monthGrid, monthOf, weekOf } from "../../shared/dates";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { useMediaQuery } from "../../shared/useMediaQuery";
import { CalendarBar } from "./CalendarBar";
import { CalendarNotices } from "./CalendarNotices";
import { OpenEntry } from "./OpenEntry";
import { MonthCompact } from "./MonthCompact";
import { MonthGrid } from "./MonthGrid";
import { useCalendar, type Calendar } from "./useCalendar";
import { useEntryForm, type EntryForm } from "./useEntryForm";
import { WeekGrid } from "./WeekGrid";
import { WeekList } from "./WeekList";

type View = "week" | "month";

interface Props {
  view: View;
  day: string;
  today: string;
  timeZone: string;
}

function range(view: View, day: string): [string, string] {
  const days = view === "week" ? weekOf(day) : monthGrid(monthOf(day));
  return [days[0] ?? day, days.at(-1) ?? day];
}

function Body(props: Props & { calendar: Calendar; form: EntryForm }) {
  const phone = useMediaQuery("(max-width: 720px)");
  const { view, day, today, calendar, form, timeZone } = props;
  const shared = { day, today, calendar };
  if (view === "month") {
    return phone ? <MonthCompact {...shared} /> : <MonthGrid {...shared} />;
  }
  if (phone) {
    return <WeekList {...shared} />;
  }
  const now = { day: today, hour: hoursIn(timeZone) };
  return <WeekGrid day={day} now={now} calendar={calendar} form={form} />;
}

export function CalendarScreen(props: Props) {
  const { view, day } = props;
  const calendar = useCalendar(range(view, day));
  const form = useEntryForm();
  useDocumentTitle(`${view === "week" ? "Week" : "Month"} · Sonder`);

  return (
    <main className="note day">
      <CalendarBar view={view} day={day} calendar={calendar} />
      <CalendarNotices calendar={calendar} />
      <div className="calendar-body">
        <Body {...props} calendar={calendar} form={form} />
      </div>
      <OpenEntry form={form} calendar={calendar} />
    </main>
  );
}
