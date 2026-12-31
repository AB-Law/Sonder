import { useCallback, useState, type MouseEvent } from "react";

import { AiMark } from "../../shared/AiMark";
import {
  announceLinksChanged,
  useLinksChanged,
} from "../../shared/linksChanged";
import { notePath, openNote } from "../../shared/noteAddress";
import { editedWhen } from "../../shared/editedWhen";
import { useLoad } from "../../shared/useLoad";
import { readLinkedHere, type Source } from "./backlinkApi";
import { putLinkBack, removeAiLink } from "./foundApi";
import { linkedSentence } from "../../shared/linkedSentence";
import "./found.css";

/** A journal page is named by its day already, so it says what it is instead. */
function About({ source }: { source: Source }) {
  return source.journal ? (
    "Journal"
  ) : (
    <time dateTime={source.editedAt}>{editedWhen(source.editedAt)}</time>
  );
}

function Said({ text, name }: { text: string; name: string }) {
  const { before, link, after } = linkedSentence(text, name);
  return (
    <>
      “{before}
      {link && <mark>{link}</mark>}
      {after}”
    </>
  );
}

/** Removes an AI link from here, with a way back. */
function RemoveAi({ source }: { source: Source }) {
  const [removed, setRemoved] = useState(false);
  const [failed, setFailed] = useState(false);
  const { noteId, aiLink } = source;
  if (!aiLink) {
    return null;
  }
  const toggle = async () => {
    const done = removed
      ? await putLinkBack(noteId, aiLink)
      : await removeAiLink(aiLink.id);
    setFailed(!done);
    if (done) {
      setRemoved(!removed);
      // Once it is back it has a new ID, so the list is read again.
      if (removed) {
        announceLinksChanged("panel");
      }
    }
  };
  return (
    <div className="found-choices">
      {removed && <span aria-live="polite">Link removed.</span>}
      <button
        type="button"
        className={removed ? "found-undo" : "note-tool"}
        aria-label={removed ? undefined : `Remove link from ${source.name}`}
        onClick={() => void toggle()}
      >
        {removed ? "Undo" : "Remove link"}
      </button>
      {failed && <span role="alert">That was not saved. Try again.</span>}
    </div>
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
    <li className={source.aiLink ? "by-ai" : undefined}>
      {source.aiLink && (
        <>
          <AiMark />{" "}
        </>
      )}
      <a href={notePath(noteId, passage?.id)} onClick={open}>
        {source.name || "Untitled note"}
      </a>
      <span>
        {passage ? (
          <Said text={passage.text} name={name} />
        ) : (
          "No sentence to show: the link is not in its text."
        )}{" "}
        <About source={source} />
      </span>
      <RemoveAi source={source} />
    </li>
  );
}

function Sources({ noteId }: { noteId: string }) {
  const load = useCallback(() => readLinkedHere(noteId), [noteId]);
  const { state, retry, replace } = useLoad(load);
  const reload = useCallback(() => {
    void load().then((value) => {
      if (value) {
        replace(value);
      }
    });
  }, [load, replace]);
  useLinksChanged("panel", reload);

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
        <SourceRow
          key={`${source.noteId}:${source.aiLink?.id ?? ""}`}
          source={source}
          name={name}
        />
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
