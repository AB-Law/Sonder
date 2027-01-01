/** The daily page, and the week and month around it. */
import type { ComponentType } from "react";

import type { DayEditorProps } from "../../shared/dayEditor";
import { todayIn } from "../../shared/dates";
import { useCalendarView } from "../../shared/todayAddress";
import { CalendarScreen } from "./CalendarScreen";
import { DayScreen } from "./DayScreen";
import "./today.css";
import "./calendar.css";

interface Props {
  /** A date, or "today". */
  asked: string;
  /** The saved time zone, or this computer's while none is saved. */
  timeZone: string;
  Editor: ComponentType<DayEditorProps>;
}

export function TodayScreen({ asked, timeZone, Editor }: Props) {
  const view = useCalendarView();
  const today = todayIn(timeZone);

  if (view === "day") {
    return (
      <DayScreen
        asked={asked}
        today={today}
        timeZone={timeZone}
        Editor={Editor}
      />
    );
  }
  const day = asked === "today" ? today : asked;
  return (
    <CalendarScreen view={view} day={day} today={today} timeZone={timeZone} />
  );
}
