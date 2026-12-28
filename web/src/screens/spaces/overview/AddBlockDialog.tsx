import { useEffect, useRef } from "react";

import type { NoteType } from "../../../api/client";
import { BUTTON } from "../../../shared/controlStyles";
import { blockName } from "./blockNames";

interface Props {
  /** The types that have no block yet. */
  types: NoteType[];
  onPick: (type: NoteType) => void;
  onClose: () => void;
}

/** Which kind of note the new block lists. It opens as soon as it is rendered. */
export function AddBlockDialog({ types, onPick, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  return (
    <dialog
      ref={dialog}
      aria-labelledby="add-block-name"
      onClose={onClose}
      className="m-auto w-[min(26rem,calc(100%-2rem))] rounded-xl border border-line bg-page p-5 text-ink backdrop:bg-black/50"
    >
      <h2 id="add-block-name" className="font-writing text-2xl">
        Add a block
      </h2>
      <p className="text-quiet">
        {types.length > 0
          ? "It lists this space's notes of one kind."
          : "Every note type has a block already."}
      </p>
      <div className="my-3 grid">
        {types.map((type) => (
          <button
            key={type.id}
            type="button"
            className="min-h-11 cursor-pointer border-t border-line px-2 text-left wrap-anywhere hover:bg-panel"
            onClick={() => {
              dialog.current?.close();
              onPick(type);
            }}
          >
            {blockName(type.name)}
          </button>
        ))}
      </div>
      <div className="flex justify-end">
        <button
          type="button"
          className={BUTTON}
          onClick={() => dialog.current?.close()}
        >
          Cancel
        </button>
      </div>
    </dialog>
  );
}
