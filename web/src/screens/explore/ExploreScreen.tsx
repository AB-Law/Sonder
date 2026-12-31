/**
 * The graph around one note (/#explore/<id>): loading, failed, not there, empty
 * or drawn.
 */
import { useCallback, type ReactNode } from "react";

import { countOf, type Filters } from "../../shared/graph/filters";
import { useAsked } from "../../shared/graph/useAsked";
import { LIBRARY_ADDRESS } from "../../shared/libraryAddress";
import { openNote } from "../../shared/noteAddress";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { Explorer } from "./Explorer";
import { readNear } from "./exploreApi";
import "./explore.css";

function Page({ noteId, children }: { noteId: string; children: ReactNode }) {
  return (
    <main className="explore">
      <header className="explore-head">
        <button
          type="button"
          className="explore-tool"
          onClick={() => {
            openNote(noteId);
          }}
        >
          ← Note
        </button>
        <span className="explore-quiet">Explore</span>
      </header>
      {children}
    </main>
  );
}

function Nothing({ title, words }: { title: string; words: string }) {
  return (
    <div className="explore-blank">
      <h1>{title}</h1>
      <p>{words}</p>
      <a className="text-accent underline" href={LIBRARY_ADDRESS}>
        Go to the Library
      </a>
    </div>
  );
}

function Content({ noteId }: { noteId: string }) {
  const read = useCallback(
    (after: number, filters: Filters) => readNear(noteId, after, filters),
    [noteId],
  );
  const { after, filters, state, retry, showPage, narrow } = useAsked(read);

  if (state.kind === "loading") {
    return (
      <p role="status" className="explore-blank">
        Loading the graph…
      </p>
    );
  }
  if (state.kind === "failed") {
    return (
      <div role="alert" className="explore-blank">
        <h1>The graph did not open</h1>
        <p>Sonder is not answering. Nothing you wrote is lost.</p>
        <PrimaryButton onClick={retry}>Try again</PrimaryButton>
      </div>
    );
  }
  // What it was read with: newer filters may still be on their way.
  const { value: explored, filters: answered } = state.value;
  if (explored === "missing") {
    return (
      <Nothing
        title="There is no such note"
        words="Nothing is stored at this address."
      />
    );
  }
  if (explored.total === 0 && countOf(answered) === 0) {
    return (
      <Nothing
        title="Nothing to explore yet"
        words="Type @ in a note to link it to another. Linked notes show up here."
      />
    );
  }
  return (
    <Explorer
      noteId={noteId}
      explored={explored}
      filters={filters}
      onFilters={narrow}
      onFirst={
        after > 0
          ? () => {
              showPage(0);
            }
          : null
      }
      onMore={showPage}
    />
  );
}

export function ExploreScreen({ noteId }: { noteId: string }) {
  useDocumentTitle("Explore · Sonder");
  return (
    <Page noteId={noteId}>
      {/* A graph around another note starts again, with no filters. */}
      <Content key={noteId} noteId={noteId} />
    </Page>
  );
}
