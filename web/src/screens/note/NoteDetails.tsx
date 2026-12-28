import { useId, useRef } from "react";

import { DetailsBody } from "./DetailsBody";
import "./details.css";

interface Props {
  noteId: string;
  stored: boolean;
  open: boolean;
  onOpen: (open: boolean) => void;
}

/** The "Details" button and the panel it opens beside the text. */
export function NoteDetails({ noteId, stored, open, onOpen }: Props) {
  const button = useRef<HTMLButtonElement>(null);
  const id = useId();

  function close() {
    onOpen(false);
    button.current?.focus();
  }

  return (
    <>
      <button
        ref={button}
        type="button"
        className="note-tool"
        aria-expanded={open}
        aria-controls={open ? id : undefined}
        onClick={() => {
          onOpen(!open);
        }}
      >
        Details
      </button>
      {open && (
        <aside id={id} className="details" aria-label="Details">
          <button type="button" className="note-tool" onClick={close}>
            Close
          </button>
          <h2>Details</h2>
          {stored ? (
            <DetailsBody noteId={noteId} />
          ) : (
            <p>Write something first, then give the note a type.</p>
          )}
        </aside>
      )}
    </>
  );
}
