import { useEffect, useRef, useState } from "react";

import { openHome } from "../../shared/noteAddress";
import { PrimaryButton } from "../../shared/PrimaryButton";
import type { Loaded } from "../../shared/useLoad";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import type { Thought } from "./inboxApi";
import { SortDialog } from "./SortDialog";
import { ThoughtRows } from "./ThoughtRows";
import { useInbox } from "./useInbox";

function counted(count: number): string {
  return count === 1
    ? "1 thought waiting."
    : `${String(count)} thoughts waiting.`;
}

interface WaitingProps {
  thoughts: Thought[];
  onSort: (thought: Thought) => void;
}

function Waiting({ thoughts, onSort }: WaitingProps) {
  return (
    <>
      <p className="text-quiet">
        {thoughts.length > 0 && `${counted(thoughts.length)} `}No cloud AI reads
        them.
      </p>
      {thoughts.length === 0 ? (
        <div>
          <h2 className="font-writing text-2xl">Inbox clear</h2>
          <p>Press C whenever something comes to mind.</p>
        </div>
      ) : (
        <>
          <ThoughtRows thoughts={thoughts} onSort={onSort} />
          <p className="hidden text-[13px] text-quiet md:block">
            <kbd>J</kbd> <kbd>K</kbd> move · <kbd>E</kbd> sort
          </p>
        </>
      )}
    </>
  );
}

interface ListingProps {
  state: Loaded<Thought[]>;
  onRetry: () => void;
  onSort: (thought: Thought) => void;
}

/** The heading, and what is waiting once it has been read. */
function Listing({ state, onRetry, onSort }: ListingProps) {
  if (state.kind === "failed") {
    return (
      <div role="alert" className="grid justify-items-start gap-3">
        <h1 className="font-display text-[44px] leading-none">
          The Inbox did not open
        </h1>
        <p>Sonder is not answering. Nothing you wrote is lost.</p>
        <PrimaryButton onClick={onRetry}>Try again</PrimaryButton>
      </div>
    );
  }
  return (
    <>
      <h1
        tabIndex={-1}
        className="font-display text-[44px] leading-none outline-none"
      >
        Inbox
      </h1>
      {state.kind === "loading" ? (
        <p role="status" className="text-quiet">
          Loading the Inbox…
        </p>
      ) : (
        <Waiting thoughts={state.value} onSort={onSort} />
      )}
    </>
  );
}

/**
 * Which thought is being sorted, and where the keyboard goes afterwards: the
 * row that took its place, or the heading when none is left.
 */
function useSorting() {
  const main = useRef<HTMLElement>(null);
  const [thought, setThought] = useState<Thought | null>(null);
  const [moved, setMoved] = useState("");
  const sortedAt = useRef<number | null>(null);

  useEffect(() => {
    const place = sortedAt.current;
    if (thought !== null || place === null) {
      return;
    }
    sortedAt.current = null;
    const buttons = main.current?.querySelectorAll<HTMLElement>("li button");
    const next = buttons?.[Math.min(place, buttons.length - 1)];
    (next ?? main.current?.querySelector("h1"))?.focus();
  }, [thought]);

  return {
    main,
    thought,
    moved,
    open: (chosen: Thought) => {
      setMoved("");
      setThought(chosen);
    },
    sortedFrom: (place: number) => {
      sortedAt.current = place;
      setMoved("Moved to the Library");
    },
    close: () => {
      setThought(null);
    },
  };
}

/** Captured thoughts, waiting to be sorted. */
export function InboxScreen() {
  useDocumentTitle("Inbox · Sonder");
  const { state, retry, refresh, remove } = useInbox();
  const { main, thought, moved, open, sortedFrom, close } = useSorting();

  function sorted(noteId: string) {
    const thoughts = state.kind === "ready" ? state.value : [];
    sortedFrom(thoughts.findIndex((each) => each.note_id === noteId));
    remove(noteId);
  }

  return (
    <main
      ref={main}
      className="arrive mx-auto grid max-w-170 content-start gap-5 px-5 py-9"
    >
      <button
        type="button"
        className="min-h-11 cursor-pointer justify-self-start text-accent underline"
        onClick={openHome}
      >
        Back to Sonder
      </button>
      <Listing state={state} onRetry={retry} onSort={open} />
      <p role="status" className="text-sm text-quiet">
        {moved}
      </p>
      {thought && (
        <SortDialog
          thought={thought}
          onSorted={() => {
            sorted(thought.note_id);
          }}
          onGone={refresh}
          onClose={close}
        />
      )}
    </main>
  );
}
