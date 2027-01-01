import { useEffect, useRef, type MouseEvent } from "react";

import type { ListedNote } from "../../api/client";
import { openNote } from "../../shared/noteAddress";
import { editedWhen } from "../../shared/editedWhen";

/** Opens in place, unless the click asks for a new tab or window. */
function open(event: MouseEvent, id: string) {
  if (event.ctrlKey || event.metaKey || event.shiftKey) {
    return;
  }
  event.preventDefault();
  openNote(id);
}

/** Such as "Book · #cities #water · last month". */
function aboutLine({ type_name, labels, edited_at }: ListedNote): string {
  const tags = labels.map((label) => `#${label}`).join(" ");
  return [type_name ?? "No type", tags, editedWhen(edited_at)]
    .filter(Boolean)
    .join(" · ");
}

function Row({ note }: { note: ListedNote }) {
  return (
    <li className="flex flex-wrap items-center justify-between gap-x-4 border-b border-line py-3">
      <div className="min-w-0 wrap-anywhere">
        <a
          href={`/notes/${note.id}`}
          className="flex min-h-11 items-center font-writing text-xl"
          onClick={(event) => {
            open(event, note.id);
          }}
        >
          {note.name || "Untitled"}
        </a>
        {note.preview && <p className="line-clamp-1">{note.preview}</p>}
      </div>
      <div className="flex flex-wrap items-center gap-2 text-sm">
        {note.spaces?.map((space, place) => (
          <span
            // Two spaces may share a name.
            key={`${space}-${String(place)}`}
            className="rounded-full border border-control px-2.5 py-0.5"
          >
            {space}
          </span>
        ))}
        <p className="text-quiet">{aboutLine(note)}</p>
      </div>
    </li>
  );
}

interface Props {
  notes: ListedNote[];
  /** The row whose link takes the keyboard when it appears. */
  focusAt: number | null;
}

export function NoteRows({ notes, focusAt }: Props) {
  const list = useRef<HTMLUListElement>(null);

  useEffect(() => {
    if (focusAt !== null) {
      list.current?.querySelectorAll("a")[focusAt]?.focus();
    }
  }, [focusAt]);

  return (
    <ul ref={list} aria-label="Notes" className="border-t border-line">
      {notes.map((note) => (
        <Row key={note.id} note={note} />
      ))}
    </ul>
  );
}
