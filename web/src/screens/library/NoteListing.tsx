import type { Chosen } from "../../shared/libraryAddress";
import { NoMatches } from "./NoMatches";
import { NoteRows } from "./NoteRows";
import { BUTTON } from "../../shared/controlStyles";
import { useNotePages } from "./useBrowse";
import { Waiting } from "./Waiting";

/** The notes that match, a page at a time. Give it a new key when that changes. */
export function NoteListing({ chosen }: { chosen: Chosen }) {
  const { state, retry, more, added, showMore } = useNotePages(chosen);

  if (state.kind !== "ready") {
    return <Waiting state={state.kind} what="the notes" onRetry={retry} />;
  }
  const { notes, next } = state.value;
  if (notes.length === 0) {
    return <NoMatches chosen={chosen} />;
  }
  return (
    <>
      <NoteRows notes={notes} focusAt={added} />
      {more === "failed" && (
        <p role="alert">Sonder is not answering. Try again.</p>
      )}
      {next && (
        <button
          type="button"
          className={`${BUTTON} justify-self-start`}
          aria-disabled={more === "loading"}
          onClick={() => void showMore()}
        >
          {more === "loading" ? "Loading…" : "Show more notes"}
        </button>
      )}
    </>
  );
}
