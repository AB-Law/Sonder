/** Adding, moving and removing blocks, one stored change at a time. */
import { useEffect, useRef, useState } from "react";

import type { OverviewBlock } from "../../../api/client";
import { useOnline } from "../../../shared/useOnline";
import { blockName } from "./blockNames";
import { readOverview, saveBlocks, type Overview } from "./overviewApi";

export interface Removed {
  typeId: string;
  name: string;
  index: number;
}

/** After a change, the keyboard goes to the element with this ID. */
function useFocusNext(shown: Overview) {
  const next = useRef<string | null>(null);
  useEffect(() => {
    if (next.current !== null) {
      document.getElementById(next.current)?.focus();
      next.current = null;
    }
  }, [shown]);
  return (id: string) => {
    next.current = id;
  };
}

/** Stores a new order, then reads the space again to show what is in it. */
function useStore(id: string, onStored: (fresh: Overview) => void) {
  const online = useOnline();
  const busy = useRef(false);
  const [failed, setFailed] = useState(false);

  async function store(typeIds: string[]): Promise<boolean> {
    if (!online || busy.current) {
      return false;
    }
    busy.current = true;
    setFailed(false);
    const fresh = (await saveBlocks(id, typeIds))
      ? await readOverview(id)
      : null;
    busy.current = false;
    if (fresh === null || fresh === "missing") {
      setFailed(true);
      return false;
    }
    onStored(fresh);
    return true;
  }

  return { online, failed, store };
}

/** The order with one block in its new place, or null at either end. */
function movedTo(blocks: OverviewBlock[], from: number, to: number) {
  const block = blocks[from];
  if (!block || to < 0 || to >= blocks.length) {
    return null;
  }
  const type = block.note_type_id;
  const ids = blocks.map((each) => each.note_type_id);
  const place = `${String(to + 1)} of ${String(blocks.length)}`;
  return {
    typeIds: ids.toSpliced(from, 1).toSpliced(to, 0, type),
    words: `${blockName(block.type_name)} is now ${place}`,
    focus: `${to < from ? "up" : "down"}-${type}`,
  };
}

export function useArranging(
  shown: Overview,
  onStored: (fresh: Overview) => void,
) {
  const { online, failed, store } = useStore(shown.space.id, onStored);
  const [removed, setRemoved] = useState<Removed | null>(null);
  const [said, setSaid] = useState("");
  const focus = useFocusNext(shown);
  const ids = shown.blocks.map((block) => block.note_type_id);

  async function change(typeIds: string[], words: string, then: string) {
    setSaid("");
    focus(then);
    const stored = await store(typeIds);
    if (stored) {
      setRemoved(null);
      setSaid(words);
    }
    return stored;
  }

  return {
    online,
    failed,
    said,
    removed,
    forgetRemoved: () => {
      setRemoved(null);
    },
    move: (from: number, to: number) => {
      const moved = movedTo(shown.blocks, from, to);
      if (moved) {
        void change(moved.typeIds, moved.words, moved.focus);
      }
    },
    remove: async (index: number) => {
      const block = shown.blocks[index];
      if (!block) {
        return;
      }
      const name = blockName(block.type_name);
      if (await change(ids.toSpliced(index, 1), "", "undo-remove")) {
        setRemoved({ typeId: block.note_type_id, name, index });
      }
    },
    undo: () => {
      if (removed) {
        const back = ids.toSpliced(removed.index, 0, removed.typeId);
        void change(
          back,
          `${removed.name} is back`,
          `remove-${removed.typeId}`,
        );
      }
    },
    add: (typeId: string, name: string) =>
      change([...ids, typeId], `Added ${name}`, "add-block"),
  };
}

export type Arranging = ReturnType<typeof useArranging>;
