import { useEffect, useRef, type SyntheticEvent } from "react";

import { PrimaryButton } from "../../shared/PrimaryButton";
import { LetterChoice } from "./LetterChoice";
import { ThoughtBox } from "./ThoughtBox";
import type { Status } from "./useCapture";

interface Props {
  words: string;
  status: Status;
  letter: boolean;
  /** The thought is stored, so the box has finished. */
  done: boolean;
  onWrite: (words: string) => void;
  onSave: () => void;
  onLetter: (on: boolean) => void;
  onClose: () => void;
}

/** The capture box, over whatever screen is open. It opens once rendered. */
export function CaptureDialog(props: Props) {
  const { words, status, letter, done } = props;
  const { onWrite, onSave, onLetter, onClose } = props;
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    dialog.current?.showModal();
    dialog.current?.querySelector("textarea")?.focus();
  }, []);

  // Closing the box, not just removing it, gives the focus back.
  useEffect(() => {
    if (done) {
      dialog.current?.close();
    }
  }, [done]);

  function submit(event: SyntheticEvent) {
    event.preventDefault();
    onSave();
  }

  return (
    <dialog
      ref={dialog}
      aria-labelledby="capture-name"
      onClose={onClose}
      className="m-auto w-[min(32rem,calc(100%-2rem))] rounded-xl border border-line bg-page p-5 text-ink backdrop:bg-black/50"
    >
      <form className="grid gap-4" onSubmit={submit}>
        <h2 id="capture-name" className="font-writing text-2xl">
          Capture
        </h2>
        <ThoughtBox
          words={words}
          status={status}
          onWrite={onWrite}
          onSave={onSave}
        />
        <p className="text-sm text-quiet">
          Goes to the Inbox. No cloud AI reads it. Ctrl Enter saves.
        </p>
        <LetterChoice on={letter} onChoose={onLetter} />
        <div className="flex justify-end gap-2">
          <button
            type="button"
            className="min-h-11 cursor-pointer rounded-lg border border-line px-3.5 text-sm font-medium"
            onClick={() => dialog.current?.close()}
          >
            Cancel
          </button>
          <PrimaryButton busy={status === "saving"}>
            {status === "saving" ? "Saving…" : "Save"}
          </PrimaryButton>
        </div>
      </form>
    </dialog>
  );
}
