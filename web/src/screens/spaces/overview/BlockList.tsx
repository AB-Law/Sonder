import type { MouseEvent } from "react";

import type { BlockNote, OverviewBlock } from "../../../api/client";
import { BUTTON } from "../../../shared/controlStyles";
import { notePath, openNote } from "../../../shared/noteAddress";
import { StatusLabel } from "../../../shared/StatusLabel";
import { blockName } from "./blockNames";
import type { Wanted } from "./StatusFilter";
import type { Arranging } from "./useArranging";

const ACT = `${BUTTON} aria-disabled:cursor-default aria-disabled:opacity-55`;

/** Opens in place, unless the click asks for a new tab or window. */
function open(event: MouseEvent, id: string) {
  if (event.ctrlKey || event.metaKey || event.shiftKey) {
    return;
  }
  event.preventDefault();
  openNote(id);
}

interface NotesProps {
  block: OverviewBlock;
  wanted: Wanted;
}

function Notes({ block, wanted }: NotesProps) {
  const notes = wanted
    ? block.notes.filter((note) => note.status === wanted)
    : block.notes;
  if (notes.length === 0) {
    const kind = block.type_name.toLowerCase();
    return (
      <p className="border-t border-line px-2.5 py-2 text-quiet">
        {block.notes.length === 0
          ? `No ${kind} yet.`
          : `No ${kind} has this status.`}
      </p>
    );
  }
  return (
    <ul>
      {notes.map((note: BlockNote) => (
        <li
          key={note.id}
          className="border-t border-line px-2.5 py-2 wrap-anywhere"
        >
          <div className="flex items-center justify-between gap-3">
            <a
              href={notePath(note.id)}
              className={`flex min-h-11 min-w-0 items-center font-writing text-xl ${note.status === "discarded" ? "text-quiet" : ""}`}
              onClick={(event) => {
                open(event, note.id);
              }}
            >
              {note.name || "Untitled"}
            </a>
            {note.status && <StatusLabel status={note.status} />}
          </div>
          {note.preview && <p className="line-clamp-1">{note.preview}</p>}
        </li>
      ))}
    </ul>
  );
}

interface ControlsProps {
  block: OverviewBlock;
  index: number;
  count: number;
  arranging: Arranging;
}

function Controls({ block, index, count, arranging }: ControlsProps) {
  const type = block.note_type_id;
  const name = blockName(block.type_name);
  const off = !arranging.online;
  const acts = [
    {
      way: "up",
      words: "Move up",
      stuck: off || index === 0,
      act: () => {
        arranging.move(index, index - 1);
      },
    },
    {
      way: "down",
      words: "Move down",
      stuck: off || index === count - 1,
      act: () => {
        arranging.move(index, index + 1);
      },
    },
    {
      way: "remove",
      words: "Remove",
      stuck: off,
      act: () => {
        void arranging.remove(index);
      },
    },
  ];
  return (
    <div className="flex flex-wrap gap-2 max-sm:w-full">
      {acts.map(({ way, words, stuck, act }) => (
        <button
          key={way}
          id={`${way}-${type}`}
          type="button"
          className={ACT}
          aria-label={`${words} ${name}`}
          aria-disabled={stuck}
          onClick={act}
        >
          {words}
        </button>
      ))}
    </div>
  );
}

interface Props {
  blocks: OverviewBlock[];
  /** While arranging, each block shows its buttons and not its notes. */
  editing: boolean;
  arranging: Arranging;
  /** Only notes with this status are listed. */
  wanted: Wanted;
  /** "+ New" was pressed under the block of this type. */
  onNew: (typeId: string) => void;
}

export function BlockList(props: Props) {
  const { blocks, editing, arranging, wanted, onNew } = props;
  return (
    <div>
      {blocks.map((block, index) => (
        <section
          key={block.note_type_id}
          aria-label={blockName(block.type_name)}
          className={editing ? "border-t border-line py-2.5" : "pt-4 pb-2"}
        >
          <header className="mb-1 flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-writing text-2xl break-words">
              {blockName(block.type_name)}
            </h2>
            {editing && (
              <Controls
                block={block}
                index={index}
                count={blocks.length}
                arranging={arranging}
              />
            )}
          </header>
          {!editing && (
            <>
              <Notes block={block} wanted={wanted} />
              <button
                type="button"
                className="min-h-11 cursor-pointer px-2.5 text-sm font-medium text-accent wrap-anywhere aria-disabled:cursor-default aria-disabled:opacity-55"
                aria-disabled={!arranging.online}
                onClick={() => {
                  if (arranging.online) {
                    onNew(block.note_type_id);
                  }
                }}
              >
                + New {block.type_name.toLowerCase()}
              </button>
            </>
          )}
        </section>
      ))}
    </div>
  );
}
