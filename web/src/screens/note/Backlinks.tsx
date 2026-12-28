import { useCallback, type MouseEvent } from "react";

import { notePath, openNote } from "../../shared/noteAddress";
import { useLoad } from "../../shared/useLoad";
import { readLinkedHere, type Source } from "./backlinkApi";
import { linkedSentence } from "./linkedSentence";

function Said({ text, name }: { text: string; name: string }) {
  const { before, link, after } = linkedSentence(text, name);
  return (
    <span>
      “{before}
      {link && <mark>{link}</mark>}
      {after}”
    </span>
  );
}

function SourceRow({ source, name }: { source: Source; name: string }) {
  const { noteId, passage } = source;

  const open = (event: MouseEvent) => {
    // With a modifier the browser opens it in a new tab, as for any link.
    if (!event.ctrlKey && !event.metaKey && !event.shiftKey) {
      event.preventDefault();
      openNote(noteId, passage?.id);
    }
  };

  return (
    <li>
      <a href={notePath(noteId, passage?.id)} onClick={open}>
        {source.name || "Untitled note"}
      </a>
      {passage ? (
        <Said text={passage.text} name={name} />
      ) : (
        <span>No sentence to show: the link is not in its text.</span>
      )}
    </li>
  );
}

function Sources({ noteId }: { noteId: string }) {
  const load = useCallback(() => readLinkedHere(noteId), [noteId]);
  const { state, retry } = useLoad(load);

  if (state.kind === "loading") {
    return <p aria-live="polite">Loading links…</p>;
  }
  if (state.kind === "failed") {
    return (
      <div role="alert">
        <p>Links to this note did not load.</p>
        <button type="button" className="note-tool" onClick={retry}>
          Try again
        </button>
      </div>
    );
  }
  const { name, sources } = state.value;
  if (sources.length === 0) {
    return <Nothing />;
  }
  return (
    <ul className="backlinks">
      {sources.map((source) => (
        <SourceRow key={source.noteId} source={source} name={name} />
      ))}
    </ul>
  );
}

function Nothing() {
  return (
    <p>Nothing links here yet. Type @ in another note to link this one.</p>
  );
}

/** The "Linked here" part of the Details panel. */
export function Backlinks({
  noteId,
  stored,
}: {
  noteId: string;
  stored: boolean;
}) {
  return (
    <>
      <h2>Linked here</h2>
      {/* A note the server does not have yet cannot have been linked to. */}
      {stored ? <Sources noteId={noteId} /> : <Nothing />}
    </>
  );
}
