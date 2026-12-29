import { useEffect, useRef, useState } from "react";

import type { SharedNote, SharedReason } from "../../../api/client";
import { BUTTON } from "../../../shared/controlStyles";
import { takeOut } from "./settingsApi";

const REASONS: Record<SharedReason, string> = {
  other_space: "Also in another space",
  journal: "A journal page",
  linked: "Linked to a note outside this space",
};

interface RowProps {
  note: SharedNote;
  onTake: (id: string) => void;
}

/** One shared note, why it is shared, and the way to take it out. */
function Row({ note, onTake }: RowProps) {
  const name = note.name || "Untitled";
  return (
    <li className="flex flex-wrap items-center justify-between gap-2 border-t border-line py-2">
      <span className="grid min-w-0 wrap-anywhere">
        <strong className="text-sm">{name}</strong>
        <small className="text-[13px] text-quiet">
          {note.reasons.map((reason) => REASONS[reason]).join(" · ")}
        </small>
      </span>
      <button
        type="button"
        className={BUTTON}
        aria-label={`Take ${name} out of this space`}
        onClick={() => {
          onTake(note.id);
        }}
      >
        Take out
      </button>
    </li>
  );
}

interface Props {
  spaceId: string;
  notes: SharedNote[];
  /** A note has left the space. */
  onTaken: () => void;
  onClose: () => void;
}

/** Why the space cannot be kept separate yet: the notes it shares. */
export function SplitDialog({ spaceId, notes, onTaken, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [left, setLeft] = useState(notes);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  async function take(noteId: string) {
    setFailed(false);
    if (!(await takeOut(spaceId, noteId))) {
      setFailed(true);
      return;
    }
    setLeft((now) => now.filter((note) => note.id !== noteId));
    // The pressed button has gone, so the keyboard stays in the dialog.
    dialog.current?.focus();
    onTaken();
  }

  return (
    <dialog
      ref={dialog}
      tabIndex={-1}
      aria-labelledby="split-name"
      onClose={onClose}
      className="m-auto w-[min(26rem,calc(100%-2rem))] rounded-xl border border-line bg-page p-5 text-ink backdrop:bg-black/50"
    >
      <h2 id="split-name" className="font-writing text-2xl">
        {left.length > 0 ? "Split these notes first" : "Nothing left to split"}
      </h2>
      <p className="text-quiet">
        {left.length > 0
          ? "This space shares them with your other notes. Take each out of this space, or remove what shares it, then keep it separate. Nothing is copied or deleted."
          : "Turn on Keep separate again in Space settings."}
      </p>
      <ul className="my-3">
        {left.map((note) => (
          <Row key={note.id} note={note} onTake={(id) => void take(id)} />
        ))}
      </ul>
      {failed && (
        <p role="alert" className="text-sm font-medium text-danger">
          That was not saved. Try again.
        </p>
      )}
      <div className="flex justify-end">
        <button
          type="button"
          className={BUTTON}
          onClick={() => dialog.current?.close()}
        >
          Close
        </button>
      </div>
    </dialog>
  );
}
