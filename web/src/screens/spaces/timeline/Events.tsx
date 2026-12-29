/** The list of events, and the form over it. */
import { useEffect, useRef, useState, type ReactNode } from "react";

import type { TimelineEvent } from "../../../api/client";
import { PRIMARY } from "../../../shared/primaryStyle";
import { useOnline } from "../../../shared/useOnline";
import { EventDialog } from "./EventDialog";
import { EventList } from "./EventList";
import type { Timeline } from "./timelineApi";

/** After a change, the keyboard goes to the element with this ID. */
function useFocusNext(shown: Timeline) {
  const next = useRef<string | null>(null);
  useEffect(() => {
    if (next.current !== null) {
      document.getElementById(next.current)?.focus();
      next.current = null;
    }
  }, [shown]);
  return (id: string) => {
    next.current = id;
  };
}

/** The event being changed, or null for one being added. */
interface Form {
  event: TimelineEvent | null;
  /** A new one for every opening, so each gets a dialog of its own. */
  turn: number;
}

/**
 * A browser says a dialog closed a moment after it has. Without the turn, a
 * form asked for in that moment would be shut by the last one's news.
 */
function useOpenForm(online: boolean) {
  const [open, setOpen] = useState<Form | null>(null);
  const turns = useRef(0);
  return {
    open,
    show: (event: TimelineEvent | null) => {
      if (online) {
        turns.current += 1;
        setOpen({ event, turn: turns.current });
      }
    },
    shut: () => {
      setOpen(null);
    },
  };
}

function AddEvent(props: { online: boolean; onPress: () => void }) {
  return (
    <div className="justify-self-start">
      <button
        id="add-event"
        type="button"
        className={`${PRIMARY} cursor-pointer aria-disabled:cursor-default aria-disabled:opacity-55`}
        aria-disabled={!props.online}
        onClick={props.onPress}
      >
        Add event
      </button>
    </div>
  );
}

interface ListedProps {
  events: TimelineEvent[];
  online: boolean;
  /** The "Add event" button. */
  add: ReactNode;
  onChange: (event: TimelineEvent) => void;
}

function Listed({ events, online, add, onChange }: ListedProps) {
  if (events.length === 0) {
    return (
      <div className="grid gap-2 border-t border-line pt-6">
        <h2 className="font-writing text-2xl">No events yet</h2>
        <p>Give an event a date, or just say what it comes after.</p>
        {add}
      </div>
    );
  }
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-quiet">
          Earliest first. Events without a date sit where you put them.
        </p>
        {add}
      </div>
      <EventList events={events} online={online} onChange={onChange} />
    </>
  );
}

interface Props {
  shown: Timeline;
  onStored: (fresh: Timeline) => void;
}

export function Events({ shown, onStored }: Props) {
  const online = useOnline();
  const focus = useFocusNext(shown);
  const { open, show, shut } = useOpenForm(online);

  const add = (
    <AddEvent
      online={online}
      onPress={() => {
        show(null);
      }}
    />
  );

  return (
    <>
      {!online && (
        <p
          role="status"
          className="rounded-[10px] border border-line px-3.5 py-3"
        >
          Sonder is offline. The timeline can be read, not changed.
        </p>
      )}
      <Listed events={shown.events} online={online} add={add} onChange={show} />
      {open !== null && (
        <EventDialog
          key={open.turn}
          shown={shown}
          event={open.event}
          onStored={(events, next) => {
            focus(next);
            onStored({ ...shown, events });
          }}
          onClose={shut}
        />
      )}
    </>
  );
}
