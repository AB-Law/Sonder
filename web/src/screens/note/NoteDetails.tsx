import { useId } from "react";

import { openHistory } from "../../shared/historyAddress";
import { AttachedFiles } from "./AttachedFiles";
import { Backlinks } from "./Backlinks";
import { DeleteNote } from "./DeleteNote";
import { DetailsBody } from "./DetailsBody";
import { FoundInNote } from "./FoundInNote";
import { NoteSpaces } from "./NoteSpaces";
import { Reader } from "./Reader";
import { RelatedNotes } from "./RelatedNotes";
import { TopicViews } from "./TopicViews";
import { useDetailsPanel } from "./useDetailsPanel";
import "./details.css";

interface Props {
  noteId: string;
  stored: boolean;
  /** For a journal page, its date in words. Such a page has no type. */
  journal?: string | undefined;
  open: boolean;
  onOpen: (open: boolean) => void;
}

/** Where the note is filed: its spaces and type. */
function Filing({ noteId, stored }: { noteId: string; stored: boolean }) {
  if (!stored) {
    return <p>Write something first, then give the note a type.</p>;
  }
  return (
    <>
      <NoteSpaces noteId={noteId} />
      <DetailsBody noteId={noteId} />
    </>
  );
}

function FromAi({
  noteId,
  journal,
}: Readonly<{ noteId: string; journal: boolean }>) {
  return (
    <>
      {/* A journal page is a day, not a topic. */}
      {!journal && <TopicViews noteId={noteId} />}
      <FoundInNote noteId={noteId} />
      <RelatedNotes noteId={noteId} />
    </>
  );
}

/** What the panel holds. */
function Parts({ noteId, stored, journal: day }: Props) {
  const journal = day !== undefined;
  return (
    <>
      {stored && <Reader noteId={noteId} />}
      {!journal && <Filing noteId={noteId} stored={stored} />}
      {/* A file is never put on a journal page. */}
      {!journal && stored && <AttachedFiles noteId={noteId} />}
      {stored && <FromAi noteId={noteId} journal={journal} />}
      <Backlinks noteId={noteId} stored={stored} />
      {/* A note's screen has its History button in the bar instead. */}
      {journal && (
        <button
          type="button"
          className="note-tool"
          onClick={() => {
            openHistory(noteId);
          }}
        >
          History
        </button>
      )}
      {stored && <DeleteNote noteId={noteId} day={day} />}
    </>
  );
}

/** The "Details" button and the panel it opens beside the text. */
export function NoteDetails(props: Props) {
  const { open, onOpen } = props;
  const { button, panel, closer, ...keys } = useDetailsPanel(open, onOpen);
  const id = useId();

  return (
    <>
      <button
        ref={button}
        type="button"
        className="note-tool"
        aria-expanded={open}
        aria-controls={open ? id : undefined}
        aria-keyshortcuts="Control+\\ Meta+\\"
        title="Details (Ctrl or Cmd and \\)"
        onKeyDown={keys.closeOnEscape}
        onClick={() => {
          onOpen(!open);
        }}
      >
        Details
      </button>
      {open && (
        <aside
          ref={panel}
          id={id}
          className="details"
          aria-label="Details"
          onKeyDown={keys.closeOnEscape}
          onBlur={keys.closeOnLeaving}
        >
          <button
            ref={closer}
            type="button"
            className="note-tool"
            onClick={keys.close}
          >
            Close
          </button>
          <h2>Details</h2>
          <Parts {...props} />
        </aside>
      )}
    </>
  );
}
