/**
 * The graph around one note (/#explore/<id>): loading, failed, not there, empty
 * or drawn.
 */
import { useCallback, useState, type ReactNode } from "react";

import { LIBRARY_ADDRESS } from "../../shared/libraryAddress";
import { openNote } from "../../shared/noteAddress";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { useLoad } from "../../shared/useLoad";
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

export function ExploreScreen({ noteId }: { noteId: string }) {
  useDocumentTitle("Explore · Sonder");
  const [after, setAfter] = useState(0);
  const load = useCallback(() => readNear(noteId, after), [noteId, after]);
  const { state, retry } = useLoad(load);

  function content() {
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
    const read = state.value;
    if (read === "missing") {
      return (
        <Nothing
          title="There is no such note"
          words="Nothing is stored at this address."
        />
      );
    }
    if (read.total === 0) {
      return (
        <Nothing
          title="Nothing to explore yet"
          words="Type @ in a note to link it to another. Linked notes show up here."
        />
      );
    }
    return (
      <Explorer
        key={after}
        explored={read}
        onFirst={
          after > 0
            ? () => {
                setAfter(0);
              }
            : null
        }
        onMore={setAfter}
      />
    );
  }

  return <Page noteId={noteId}>{content()}</Page>;
}
