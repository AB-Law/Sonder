import type { MouseEvent } from "react";

import type { TimelineEvent } from "../../../api/client";
import { BUTTON } from "../../../shared/controlStyles";
import { notePath, openNote } from "../../../shared/noteAddress";
import { writtenDate } from "./eventDates";

/** Opens in place, unless the click asks for a new tab or window. */
function open(event: MouseEvent, id: string) {
  if (event.ctrlKey || event.metaKey || event.shiftKey) {
    return;
  }
  event.preventDefault();
  openNote(id);
}

interface RowProps {
  event: TimelineEvent;
  /** The name of the event this one is placed by, if it has no date. */
  anchor: string;
  online: boolean;
  onChange: () => void;
}

/** Such as "After The coup", or nothing for an event with a date. */
function relation({ placement }: TimelineEvent, anchor: string): string {
  if (!placement) {
    return "";
  }
  return `${placement.side === "before" ? "Before" : "After"} ${anchor}`;
}

/** A date, or else the writer's own words, never shown as if they were one. */
function When({ event, anchor }: Pick<RowProps, "event" | "anchor">) {
  if (event.date) {
    return (
      <p className="text-sm font-semibold text-accent">
        {writtenDate(event.date)}
      </p>
    );
  }
  const words = event.placement?.words;
  return (
    <p className="font-writing text-[17px] italic wrap-anywhere">
      {words ? `“${words}”` : relation(event, anchor)}
    </p>
  );
}

function Meta({ event, anchor }: Pick<RowProps, "event" | "anchor">) {
  const { placement, note } = event;
  if (!placement && !note) {
    return null;
  }
  return (
    <p className="text-[13px] wrap-anywhere text-quiet">
      {placement && `${relation(event, anchor)} · no date`}
      {placement && note && " · "}
      {note && (
        <a
          href={notePath(note.id)}
          className="underline"
          onClick={(click) => {
            open(click, note.id);
          }}
        >
          {note.name || "Untitled"}
        </a>
      )}
    </p>
  );
}

function Row({ event, anchor, online, onChange }: RowProps) {
  return (
    <li className="grid items-center gap-x-4 gap-y-1 border-t border-line px-2.5 py-3.5 sm:grid-cols-[180px_minmax(0,1fr)_auto]">
      <When event={event} anchor={anchor} />
      <div className="min-w-0">
        <h2 className="font-writing text-xl wrap-anywhere">{event.name}</h2>
        <Meta event={event} anchor={anchor} />
      </div>
      <button
        id={`change-${event.id}`}
        type="button"
        className={`${BUTTON} justify-self-end aria-disabled:cursor-default aria-disabled:opacity-55`}
        aria-label={`Change when ${event.name} happens`}
        aria-disabled={!online}
        onClick={onChange}
      >
        Change
      </button>
    </li>
  );
}

interface Props {
  events: TimelineEvent[];
  online: boolean;
  onChange: (event: TimelineEvent) => void;
}

export function EventList({ events, online, onChange }: Props) {
  const names = new Map(events.map((event) => [event.id, event.name]));
  return (
    <ol aria-label="Events">
      {events.map((event) => (
        <Row
          key={event.id}
          event={event}
          anchor={names.get(event.placement?.anchor_id ?? "") ?? ""}
          online={online}
          onChange={() => {
            onChange(event);
          }}
        />
      ))}
    </ol>
  );
}
