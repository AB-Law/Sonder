import { PrimaryButton } from "../../shared/PrimaryButton";
import type { Loaded } from "../../shared/useLoad";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { DeleteThought } from "./DeleteThought";
import type { Thought } from "./inboxApi";
import { SortDialog } from "./SortDialog";
import { ThoughtRows } from "./ThoughtRows";
import { useInbox } from "./useInbox";
import { useSorting } from "./useSorting";

function counted(count: number): string {
  return count === 1
    ? "1 thought waiting."
    : `${String(count)} thoughts waiting.`;
}

interface WaitingProps {
  thoughts: Thought[];
  onSort: (thought: Thought) => void;
  onDelete: (thought: Thought) => void;
}

function Waiting({ thoughts, onSort, onDelete }: WaitingProps) {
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
          <ThoughtRows
            thoughts={thoughts}
            onSort={onSort}
            onDelete={onDelete}
          />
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
  onDelete: (thought: Thought) => void;
}

/** The heading, and what is waiting once it has been read. */
function Listing({ state, onRetry, onSort, onDelete }: ListingProps) {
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
        <Waiting thoughts={state.value} onSort={onSort} onDelete={onDelete} />
      )}
    </>
  );
}

/** Captured thoughts, waiting to be sorted. */
export function InboxScreen() {
  useDocumentTitle("Inbox · Sonder");
  const { state, retry, refresh, remove } = useInbox();
  const { main, thought, doomed, moved, ask, keep, open, goneFrom, close } =
    useSorting();

  function gone(noteId: string, words: string) {
    const thoughts = state.kind === "ready" ? state.value : [];
    goneFrom(
      thoughts.findIndex((each) => each.note_id === noteId),
      words,
    );
    remove(noteId);
  }

  return (
    <main
      ref={main}
      className="arrive mx-auto grid max-w-170 content-start gap-5 px-5 py-9"
    >
      <Listing state={state} onRetry={retry} onSort={open} onDelete={ask} />
      <p role="status" className="text-sm text-quiet">
        {moved}
      </p>
      {thought && (
        <SortDialog
          thought={thought}
          onSorted={() => {
            gone(thought.note_id, "Moved to the Library");
          }}
          onGone={refresh}
          onClose={close}
        />
      )}
      {doomed && (
        <DeleteThought
          thought={doomed}
          onDeleted={() => {
            gone(doomed.note_id, "Deleted");
          }}
          onClose={keep}
        />
      )}
    </main>
  );
}
