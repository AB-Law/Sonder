import { useState } from "react";

import type { BinnedSummary } from "../../../api/client";
import { BUTTON } from "../../../shared/controlStyles";
import { FormDialog } from "../../../shared/FormDialog";
import { notePath } from "../../../shared/noteAddress";
import { Waiting } from "../Waiting";
import { useBin, type Done } from "./useBin";

function nameOf(note: BinnedSummary): string {
  return note.name || "Untitled";
}

function deletedOn(note: BinnedSummary): string {
  const day = new Date(note.deleted_at).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
  });
  return `Deleted ${day}`;
}

interface RowProps {
  note: BinnedSummary;
  onRestore: () => void;
  onDestroy: () => void;
}

function Row({ note, onRestore, onDestroy }: RowProps) {
  const name = nameOf(note);
  return (
    <li className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-b border-line py-3">
      <span className="grid min-w-0">
        <span className="font-writing text-lg wrap-anywhere">{name}</span>
        <span className="text-sm text-quiet">{deletedOn(note)}</span>
      </span>
      <span className="flex gap-2">
        <button
          type="button"
          className={BUTTON}
          aria-label={`Restore ${name}`}
          onClick={onRestore}
        >
          Restore
        </button>
        <button
          type="button"
          className={BUTTON}
          aria-label={`Delete ${name} for good`}
          onClick={onDestroy}
        >
          Delete for good
        </button>
      </span>
    </li>
  );
}

function Said({ done }: { done: Done | null }) {
  return (
    <output className="block text-sm font-medium">
      {done?.words}{" "}
      {done?.noteId && (
        <a className="underline" href={notePath(done.noteId)}>
          Open it
        </a>
      )}
    </output>
  );
}

export function BinTab() {
  const { state, retry, done, restore, destroy } = useBin();
  const [doomed, setDoomed] = useState<BinnedSummary | null>(null);

  return (
    <>
      <h1 className="font-display text-[44px] leading-none">Bin</h1>
      <p className="text-quiet">
        A note or thought you delete waits here for 30 days, then it is deleted
        for good. It is not in your exports.
      </p>
      <Said done={done} />
      {state.kind !== "ready" ? (
        <Waiting state={state.kind} what="your bin" onRetry={retry} />
      ) : (
        <>
          {state.value.notes.length === 0 && <p>The bin is empty.</p>}
          <ul aria-label="Deleted notes">
            {state.value.notes.map((note) => (
              <Row
                key={note.id}
                note={note}
                onRestore={() => void restore(note, nameOf(note))}
                onDestroy={() => {
                  setDoomed(note);
                }}
              />
            ))}
          </ul>
        </>
      )}
      {doomed && (
        <FormDialog
          title={`Delete ${nameOf(doomed)} for good?`}
          note="This cannot be undone."
          action="Delete for good"
          warning
          onSave={() => destroy(doomed, nameOf(doomed))}
          onClose={() => {
            setDoomed(null);
          }}
        >
          <p>
            Its text, earlier versions, links and pictures are removed. Backups
            and exports you made earlier still have it.
          </p>
        </FormDialog>
      )}
    </>
  );
}
