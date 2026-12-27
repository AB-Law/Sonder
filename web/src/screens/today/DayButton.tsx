import type { ReactNode } from "react";

interface Props {
  name: string;
  written: boolean;
  chosen: boolean;
  /** A day ahead cannot be opened. */
  ahead: boolean;
  onOpen: () => void;
  children: ReactNode;
}

/** A day in the week or the calendar. A dot marks one with writing. */
export function DayButton(props: Props) {
  return (
    <button
      type="button"
      className={props.written ? "day-button written" : "day-button"}
      aria-label={props.written ? `${props.name}, has writing` : props.name}
      aria-current={props.chosen ? "date" : undefined}
      disabled={props.ahead}
      onClick={props.onOpen}
    >
      {props.children}
    </button>
  );
}
