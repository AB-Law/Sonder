import { useState, type ReactNode } from "react";

import type { NoteType, Space } from "../../../api/client";

import { BUTTON } from "../../../shared/controlStyles";
import { Notice } from "../../../shared/Notice";
import { SPACES_ADDRESS } from "../../../shared/spacesAddress";
import { SpaceTabs } from "../SpaceTabs";
import { TEMPLATE_NAMES } from "../templates";
import { AddBlockDialog } from "./AddBlockDialog";
import { BlockList } from "./BlockList";
import { blockName } from "./blockNames";
import type { Overview } from "./overviewApi";
import { SpaceSettings } from "./SpaceSettings";
import { StatusFilter } from "./StatusFilter";
import { useArranging, type Arranging } from "./useArranging";
import { useNewNote } from "./useNewNote";
import { useStatusFilter } from "./useStatusFilter";

const ACT = `${BUTTON} aria-disabled:cursor-default aria-disabled:opacity-55`;

interface TopProps {
  name: string;
  /** Null when there is nothing to arrange. */
  editing: boolean | null;
  online: boolean;
  onArrange: () => void;
  settings: ReactNode;
}

function Top({ name, editing, online, onArrange, settings }: TopProps) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-2">
      <p className="mr-auto min-w-0 text-sm wrap-anywhere text-quiet">
        <a href={SPACES_ADDRESS} className="hover:text-accent">
          Spaces
        </a>{" "}
        / {name}
      </p>
      {editing !== null && (
        <button
          type="button"
          className={ACT}
          aria-pressed={editing}
          aria-disabled={!online}
          onClick={online ? onArrange : undefined}
        >
          {editing ? "Done" : "Arrange"}
        </button>
      )}
      {settings}
    </div>
  );
}

/** What has just happened, what went wrong, and the way to take a removal back. */
function Outcome({ arranging }: { arranging: Arranging }) {
  const { removed, failed, said, undo } = arranging;
  return (
    <>
      {failed && <Notice>That was not saved. Try again.</Notice>}
      {removed && (
        <p className="flex flex-wrap items-center gap-3">
          {removed.name} removed. Its notes stay.
          <button id="undo-remove" type="button" className={ACT} onClick={undo}>
            Undo
          </button>
        </p>
      )}
      <p role="status" className="text-sm text-quiet empty:hidden">
        {said}
      </p>
    </>
  );
}

function Bare() {
  return (
    <div className="border-t border-line pt-6">
      <h2 className="font-writing text-2xl">Nothing here yet</h2>
      <p>
        A block is a live list of one kind of note, such as people or open
        questions.
      </p>
    </div>
  );
}

function Heading({ space, online }: { space: Space; online: boolean }) {
  return (
    <>
      {!online && (
        <p
          role="status"
          className="rounded-[10px] border border-line px-3.5 py-3"
        >
          Sonder is offline. The space can be changed when the connection is
          back.
        </p>
      )}
      <h1 className="font-display text-[44px] leading-none wrap-anywhere">
        {space.name}
      </h1>
      {space.description && (
        <p className="whitespace-pre-line wrap-anywhere">{space.description}</p>
      )}
      <p className="text-quiet empty:hidden">
        {[
          TEMPLATE_NAMES[space.template],
          space.kept_separate &&
            "Kept separate: its names never mix with your other notes.",
        ]
          .filter(Boolean)
          .join(" · ")}
      </p>
      <SpaceTabs space={space} on="overview" />
    </>
  );
}

interface AddBlockProps {
  /** The types that have no block yet. */
  types: NoteType[];
  online: boolean;
  onPick: (type: NoteType) => void;
}

function AddBlock({ types, online, onPick }: AddBlockProps) {
  const [picking, setPicking] = useState(false);
  return (
    <>
      <button
        id="add-block"
        type="button"
        className={`${ACT} justify-self-start`}
        aria-disabled={!online}
        onClick={() => {
          if (online) {
            setPicking(true);
          }
        }}
      >
        + Add block
      </button>
      {picking && (
        <AddBlockDialog
          types={types}
          onPick={onPick}
          onClose={() => {
            setPicking(false);
          }}
        />
      )}
    </>
  );
}

interface Props {
  shown: Overview;
  onStored: (fresh: Overview) => void;
}

/** One space: its name and its blocks, which can be arranged. */
export function Blocks({ shown, onStored }: Props) {
  const { space, blocks, types } = shown;
  const arranging = useArranging(shown, onStored);
  const [arrange, setArrange] = useState(false);
  const newNote = useNewNote(space.id);
  const { labels, wanted, choose } = useStatusFilter(space);
  const editing = arrange && blocks.length > 0;
  const used = new Set(blocks.map((block) => block.note_type_id));

  return (
    <>
      <Top
        name={space.name}
        editing={blocks.length > 0 ? editing : null}
        online={arranging.online}
        onArrange={() => {
          arranging.forgetRemoved();
          setArrange(!editing);
        }}
        settings={
          <SpaceSettings
            space={space}
            blocks={blocks}
            online={arranging.online}
            onStored={onStored}
          />
        }
      />
      <Heading space={space} online={arranging.online} />
      <Outcome arranging={arranging} />
      {newNote.failed && (
        <Notice>The new note was not saved. Try again.</Notice>
      )}
      {labels && blocks.length > 0 && !editing && (
        <StatusFilter wanted={wanted} onChange={choose} />
      )}
      <BlockList
        wanted={wanted}
        blocks={blocks}
        editing={editing}
        arranging={arranging}
        onNew={(type) => void newNote.make(type)}
      />
      {blocks.length === 0 && <Bare />}
      <AddBlock
        types={types.filter((type) => !used.has(type.id))}
        online={arranging.online}
        onPick={(type) => {
          setArrange(false);
          void arranging.add(type.id, blockName(type.name));
        }}
      />
    </>
  );
}
