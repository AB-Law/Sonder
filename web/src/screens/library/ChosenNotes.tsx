import type { MouseEvent } from "react";

import type { Chosen } from "../../shared/libraryAddress";
import { openNote } from "../../shared/noteAddress";
import { useChosenNotes } from "./useBrowse";
import { Waiting } from "./Waiting";

/** Opens in place, unless the click asks for a new tab or window. */
function open(event: MouseEvent, id: string) {
  if (event.ctrlKey || event.metaKey || event.shiftKey) {
    return;
  }
  event.preventDefault();
  openNote(id);
}

export function ChosenNotes({ chosen }: { chosen: Chosen }) {
  const { state, retry } = useChosenNotes(chosen);

  if (state.kind !== "ready") {
    return <Waiting state={state.kind} what="the notes" onRetry={retry} />;
  }
  if (state.value.length === 0) {
    return (
      <p className="text-quiet">
        No notes here yet. Add a topic or a #label above a note’s title.
      </p>
    );
  }
  return (
    <ul aria-label="Notes">
      {state.value.map((note) => (
        <li key={note.id} className="border-b border-line">
          <a
            href={`/notes/${note.id}`}
            className="flex min-h-12 items-center font-writing text-xl"
            onClick={(event) => {
              open(event, note.id);
            }}
          >
            {note.name || "Untitled"}
          </a>
        </li>
      ))}
    </ul>
  );
}
