/** One day: its journal page, and its schedule when that is on. */
import { useState, type ComponentType } from "react";

import type { DayEditorProps } from "../../shared/dayEditor";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { hoursIn, title, weekOf } from "../../shared/dates";
import { CalendarBar } from "./CalendarBar";
import { CalendarNotices } from "./CalendarNotices";
import { OpenEntry } from "./OpenEntry";
import { DayTabs, type DayTab } from "./DayTabs";
import { JournalButtons } from "./JournalButtons";
import { Journal } from "./Journal";
import { SchedulePanel } from "./SchedulePanel";
import { useCalendar } from "./useCalendar";
import { useDay, type DayState } from "./useDay";
import { useEntryForm } from "./useEntryForm";

interface Props {
  /** A date, or "today". */
  asked: string;
  today: string;
  timeZone: string;
  Editor: ComponentType<DayEditorProps>;
}

/** The day on screen: the server's word for "today" wins over this clock. */
function shownDay(asked: string, state: DayState, today: string): string {
  if (asked !== "today") {
    return asked;
  }
  return state.kind === "ready" ? state.page.day : today;
}

/** The day asked for, and today's date as the server or this clock has it. */
function useShownDay(asked: string, clock: string) {
  const ahead = asked !== "today" && asked > clock;
  const { state, retry } = useDay(asked, ahead);
  const day = shownDay(asked, state, clock);
  return { ahead, state, retry, day, today: asked === "today" ? day : clock };
}

/** The places in the header and above the page that the editor fills. */
function useSlots() {
  const [statusSlot, setStatusSlot] = useState<HTMLDivElement | null>(null);
  const [toolbarSlot, setToolbarSlot] = useState<HTMLDivElement | null>(null);
  const [detailsSlot, setDetailsSlot] = useState<HTMLDivElement | null>(null);
  return {
    slots: { statusSlot, toolbarSlot, detailsSlot },
    setStatus: setStatusSlot,
    setToolbar: setToolbarSlot,
    setDetails: setDetailsSlot,
  };
}

export function DayScreen({ asked, today: clock, timeZone, Editor }: Props) {
  const { ahead, state, retry, day, today } = useShownDay(asked, clock);
  const week = weekOf(day);
  const calendar = useCalendar([week[0] ?? day, week[6] ?? day]);
  const form = useEntryForm();
  const [tab, setTab] = useState<DayTab>("journal");
  const [toolbarOpen, setToolbarOpen] = useState(false);
  const { slots, setStatus, setToolbar, setDetails } = useSlots();
  const heading = title(day, today);
  useDocumentTitle(`${heading} · Sonder`);
  const planned = calendar.entries.filter((entry) => entry.day === day).length;

  return (
    <main className="note day">
      <CalendarBar view="day" day={day} calendar={calendar}>
        <JournalButtons
          ahead={ahead}
          toolbarOpen={toolbarOpen}
          onToggle={() => {
            setToolbarOpen(!toolbarOpen);
          }}
          onStatusSlot={setStatus}
          onDetailsSlot={setDetails}
        />
      </CalendarBar>
      {/* With the schedule off or unknown, a failure is the journal's to tell. */}
      {calendar.shown && <CalendarNotices calendar={calendar} />}
      <div ref={setToolbar} className="day-toolbar" />
      {calendar.shown && (
        <DayTabs chosen={tab} entries={planned} onChoose={setTab} />
      )}
      <div className="day-split" data-tab={calendar.shown ? tab : "journal"}>
        <Journal
          heading={heading}
          ahead={ahead}
          state={state}
          onRetry={retry}
          Editor={Editor}
          slots={slots}
          toolbarOpen={toolbarOpen}
          onOpenToolbar={() => {
            setToolbarOpen(true);
          }}
        />
        {calendar.shown && (
          <SchedulePanel
            day={day}
            now={{ day: today, hour: hoursIn(timeZone) }}
            calendar={calendar}
            form={form}
          />
        )}
      </div>
      <OpenEntry form={form} calendar={calendar} />
    </main>
  );
}
