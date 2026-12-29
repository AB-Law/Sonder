/** The form that adds an event, or changes or removes one. */
import { useEffect, useRef, useState, type SyntheticEvent } from "react";

import type { TimelineEvent } from "../../../api/client";
import { BUTTON } from "../../../shared/controlStyles";
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { EventFields } from "./EventFields";
import { detailsOf, draftOf, type Draft } from "./eventForm";
import { removeEvent, saveEvent, type Timeline } from "./timelineApi";

interface Props {
  shown: Timeline;
  /** Null to add one. */
  event: TimelineEvent | null;
  /** `focus` is the ID of the element the keyboard goes to next. */
  onStored: (events: TimelineEvent[], focus: string) => void;
  onClose: () => void;
}

function useEventForm({ shown, event, onStored }: Props) {
  const { space, events } = shown;
  const others = events.filter((each) => each.id !== event?.id);
  // A new event keeps its ID, so sending it again cannot add it twice.
  const [id] = useState(() => event?.id ?? crypto.randomUUID());
  const [draft, setDraft] = useState<Draft>(() => draftOf(event, others));
  const [problem, setProblem] = useState("");
  const busy = useRef(false);

  async function once(work: () => Promise<boolean>): Promise<boolean> {
    if (busy.current) {
      return false;
    }
    busy.current = true;
    setProblem("");
    const done = await work();
    busy.current = false;
    return done;
  }

  async function save(): Promise<boolean> {
    const details = detailsOf(draft, id, events);
    const answer =
      typeof details === "string"
        ? details
        : await saveEvent(space.id, id, details);
    if (typeof answer === "string") {
      setProblem(answer);
      return false;
    }
    onStored(answer, `change-${id}`);
    return true;
  }

  async function remove(): Promise<boolean> {
    // The server refuses this too; here the other event can be named.
    const held = events.find((each) => each.placement?.anchor_id === id);
    const wrong = held
      ? `Move “${held.name}” first: it is placed by this event.`
      : await removeEvent(space.id, id);
    if (wrong) {
      setProblem(wrong);
      return false;
    }
    onStored(others, "add-event");
    return true;
  }

  return {
    draft,
    others,
    problem,
    change: (change: Partial<Draft>) => {
      setDraft((now) => ({ ...now, ...change }));
    },
    save: () => once(save),
    remove: () => once(remove),
  };
}

interface ActionsProps {
  /** Null while the event is being added. */
  onRemove: (() => void) | null;
  onCancel: () => void;
}

function Actions({ onRemove, onCancel }: ActionsProps) {
  return (
    <div className="flex flex-wrap items-center justify-end gap-2">
      {onRemove && (
        <button
          type="button"
          className={`${BUTTON} mr-auto text-danger`}
          onClick={onRemove}
        >
          Remove event
        </button>
      )}
      <button type="button" className={BUTTON} onClick={onCancel}>
        Cancel
      </button>
      <PrimaryButton>Save</PrimaryButton>
    </div>
  );
}

/** It opens as soon as it is rendered. */
export function EventDialog(props: Props) {
  const { shown, event, onClose } = props;
  const dialog = useRef<HTMLDialogElement>(null);
  const form = useEventForm(props);

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  async function closeAfter(work: Promise<boolean>) {
    if (await work) {
      dialog.current?.close();
    }
  }

  return (
    <dialog
      ref={dialog}
      aria-labelledby="event-title"
      onClose={onClose}
      className="m-auto w-[min(28rem,calc(100%-2rem))] rounded-xl border border-line bg-page p-5 text-ink backdrop:bg-black/50"
    >
      <form
        className="grid gap-4"
        noValidate
        onSubmit={(submit: SyntheticEvent) => {
          submit.preventDefault();
          void closeAfter(form.save());
        }}
      >
        <h2 id="event-title" className="font-writing text-2xl wrap-anywhere">
          {event ? `When “${event.name}” happens` : "Add event"}
        </h2>
        <EventFields
          draft={form.draft}
          onChange={form.change}
          others={form.others}
          notes={shown.notes}
        />
        {form.problem && (
          <p role="alert" className="text-sm font-medium text-danger">
            {form.problem}
          </p>
        )}
        <Actions
          onRemove={event ? () => void closeAfter(form.remove()) : null}
          onCancel={() => dialog.current?.close()}
        />
      </form>
    </dialog>
  );
}
