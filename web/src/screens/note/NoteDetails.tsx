import { useId } from "react";

import { Backlinks } from "./Backlinks";
import { DeleteNote } from "./DeleteNote";
import { DetailsBody } from "./DetailsBody";
import { Reader } from "./Reader";
import { useDetailsPanel } from "./useDetailsPanel";
import "./details.css";

interface Props {
  noteId: string;
  stored: boolean;
  open: boolean;
  onOpen: (open: boolean) => void;
}

/** The "Details" button and the panel it opens beside the text. */
export function NoteDetails({ noteId, stored, open, onOpen }: Props) {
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
          {stored && <Reader noteId={noteId} />}
          {stored ? (
            <DetailsBody noteId={noteId} />
          ) : (
            <p>Write something first, then give the note a type.</p>
          )}
          <Backlinks noteId={noteId} stored={stored} />
          {stored && <DeleteNote noteId={noteId} />}
        </aside>
      )}
    </>
  );
}
