import { useState } from "react";

import type { Space } from "../../../api/client";

import { BUTTON } from "../../../shared/controlStyles";
import { Notice } from "../../../shared/Notice";
import { SPACES_ADDRESS } from "../../../shared/spacesAddress";
import { TEMPLATES } from "../templates";
import { AddBlockDialog } from "./AddBlockDialog";
import { BlockList } from "./BlockList";
import { blockName } from "./blockNames";
import type { Overview } from "./overviewApi";
import { useArranging, type Arranging } from "./useArranging";

const ACT = `${BUTTON} aria-disabled:cursor-default aria-disabled:opacity-55`;

interface TopProps {
  name: string;
  /** Null when there is nothing to arrange. */
  editing: boolean | null;
  online: boolean;
  onArrange: () => void;
}

function Top({ name, editing, online, onArrange }: TopProps) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-2">
      <p className="min-w-0 text-sm wrap-anywhere text-quiet">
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
      <p className="text-quiet">
        {TEMPLATES[space.template].name}
        {space.kept_separate &&
          " · Kept separate: its names never mix with your other notes."}
      </p>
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
  const [picking, setPicking] = useState(false);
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
      />
      <Heading space={space} online={arranging.online} />
      <Outcome arranging={arranging} />
      <BlockList blocks={blocks} editing={editing} arranging={arranging} />
      {blocks.length === 0 && <Bare />}
      <button
        id="add-block"
        type="button"
        className={`${ACT} justify-self-start`}
        aria-disabled={!arranging.online}
        onClick={() => {
          if (arranging.online) {
            setPicking(true);
          }
        }}
      >
        + Add block
      </button>
      {picking && (
        <AddBlockDialog
          types={types.filter((type) => !used.has(type.id))}
          onPick={(type) => {
            setArrange(false);
            void arranging.add(type.id, blockName(type.name));
          }}
          onClose={() => {
            setPicking(false);
          }}
        />
      )}
    </>
  );
}
