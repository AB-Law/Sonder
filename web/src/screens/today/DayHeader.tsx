import { useCallback } from "react";

import { openHome } from "../../shared/noteAddress";
import { openDay, openToday } from "../../shared/todayAddress";
import { addDays } from "../../shared/dates";
import { DayPicker } from "./DayPicker";
import { useDayKeys } from "./useDayKeys";

interface Props {
  day: string;
  today: string;
  changed: ReadonlyMap<string, boolean>;
  onStatusSlot: (element: HTMLDivElement | null) => void;
  onDetailsSlot: (element: HTMLDivElement | null) => void;
  toolbarOpen: boolean;
  onToggleToolbar: () => void;
}

function useSteps(day: string, today: string) {
  const previous = useCallback(() => {
    openDay(addDays(day, -1));
  }, [day]);
  const forward = useCallback(() => {
    openDay(addDays(day, 1));
  }, [day]);
  const next = day < today ? forward : null;
  useDayKeys(previous, next);
  return { previous, next };
}

export function DayHeader(props: Props) {
  const { day, today, onStatusSlot, onDetailsSlot } = props;
  const { previous, next } = useSteps(day, today);

  return (
    <header className="note-head day-head">
      <button type="button" className="note-tool" onClick={openHome}>
        <span aria-hidden="true">←</span>{" "}
        <span className="max-[720px]:sr-only">Home</span>
      </button>
      <button
        type="button"
        className="note-tool"
        aria-label="Previous day"
        title="Previous day ([)"
        onClick={previous}
      >
        ‹
      </button>
      <button
        type="button"
        className="note-tool"
        aria-label="Next day"
        title="Next day (])"
        disabled={next === null}
        onClick={next ?? undefined}
      >
        ›
      </button>
      <DayPicker day={day} today={today} changed={props.changed} />
      {day !== today && (
        <button type="button" className="note-tool" onClick={openToday}>
          Go to today
        </button>
      )}
      <div ref={onStatusSlot} className="day-status" />
      <button
        type="button"
        className="note-tool"
        aria-label="Formatting"
        aria-pressed={props.toolbarOpen}
        onClick={props.onToggleToolbar}
      >
        Aa
      </button>
      <div ref={onDetailsSlot} className="contents" />
    </header>
  );
}
