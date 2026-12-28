import { notesAddress, type Chosen } from "../../shared/libraryAddress";
import { openNewNote } from "../../shared/noteAddress";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { BUTTON } from "../../shared/controlStyles";

/** What an empty list means depends on what it was narrowed by. */
export function NoMatches({ chosen }: { chosen: Chosen }) {
  if (chosen.label || chosen.type) {
    return (
      <div className="grid justify-items-start gap-3">
        <h2 className="font-writing text-2xl">Nothing matches</h2>
        <button
          type="button"
          className={BUTTON}
          onClick={() => {
            window.location.hash = notesAddress({ order: chosen.order });
          }}
        >
          Clear filters
        </button>
      </div>
    );
  }
  if (chosen.collection) {
    return (
      <p className="text-quiet">
        No notes here yet. Add a topic or a #label above a note’s title.
      </p>
    );
  }
  return (
    <div className="grid justify-items-start gap-3">
      <h2 className="font-writing text-2xl">No notes yet</h2>
      <p>Start writing, and your notes are listed here.</p>
      <PrimaryButton onClick={openNewNote}>New note</PrimaryButton>
    </div>
  );
}
