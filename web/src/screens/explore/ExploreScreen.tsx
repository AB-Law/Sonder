/**
 * The graph around one note (/#explore/<id>): loading, failed, not there, empty
 * or drawn.
 */
import { useCallback, useState, type ReactNode } from "react";

import { countOf, NO_FILTERS, type Filters } from "../../shared/graph/filters";
import { LIBRARY_ADDRESS } from "../../shared/libraryAddress";
import { openNote } from "../../shared/noteAddress";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { useLoad } from "../../shared/useLoad";
import { Explorer } from "./Explorer";
import { readNear, type Read } from "./exploreApi";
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

interface Asked {
  after: number;
  filters: Filters;
}

/**
 * Reads the graph as asked. The last one read stays up meanwhile, so that the
 * search box and filters are not taken from under the person using them.
 */
function useGraph(noteId: string) {
  const [asked, setAsked] = useState<Asked>({ after: 0, filters: NO_FILTERS });
  const load = useCallback(
    () => readNear(noteId, asked.after, asked.filters),
    [noteId, asked],
  );
  const { state, retry } = useLoad(load);
  const [last, setLast] = useState<Read | null>(null);
  if (state.kind === "ready" && state.value !== last) {
    setLast(state.value);
  }
  const shown =
    state.kind === "loading" && last ? { kind: "ready", value: last } : state;
  return { asked, setAsked, state: shown, retry };
}

function Content({ noteId }: { noteId: string }) {
  const { asked, setAsked, state, retry } = useGraph(noteId);

  if (state.kind === "loading") {
    return (
      <p role="status" className="explore-blank">
        Loading the graph…
      </p>
    );
  }
  if (state.kind === "failed" || !("value" in state)) {
    return (
      <div role="alert" className="explore-blank">
        <h1>The graph did not open</h1>
        <p>Sonder is not answering. Nothing you wrote is lost.</p>
        <PrimaryButton onClick={retry}>Try again</PrimaryButton>
      </div>
    );
  }
  const read = state.value;
  if (read === "missing") {
    return (
      <Nothing
        title="There is no such note"
        words="Nothing is stored at this address."
      />
    );
  }
  if (read.total === 0 && countOf(asked.filters) === 0) {
    return (
      <Nothing
        title="Nothing to explore yet"
        words="Type @ in a note to link it to another. Linked notes show up here."
      />
    );
  }
  const showPage = (after: number) => {
    setAsked({ after, filters: asked.filters });
  };
  return (
    <Explorer
      noteId={noteId}
      explored={read}
      filters={asked.filters}
      onFilters={(filters) => {
        setAsked({ after: 0, filters });
      }}
      onFirst={
        asked.after > 0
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
