/** Stores what a space is about and which kinds of notes it holds. */
import { useRef } from "react";

import type { Space } from "../../../api/client";
import { storableText } from "../../../shared/storable";
import { readOverview, saveBlocks } from "./overviewApi";
import { describeSpace, kindId } from "./settingsApi";

/** Sends a change after the ones before it, then reads the space again. */
type Store = (change: () => Promise<boolean>) => Promise<boolean>;

export function useContents(space: Space, store: Store) {
  const sent = useRef(space.description ?? "");

  /** Changes the blocks as they are when sent, not as they were when asked. */
  function changeBlocks(
    change: (typeIds: string[]) => Promise<string[] | null>,
  ): Promise<boolean> {
    return store(async () => {
      const now = await readOverview(space.id);
      if (now === null || now === "missing") {
        return false;
      }
      const ids = await change(now.blocks.map((block) => block.note_type_id));
      return ids !== null && saveBlocks(space.id, ids);
    });
  }

  function describe(typed: string): Promise<boolean> {
    const about = storableText(typed).trim();
    if (about === sent.current) {
      return Promise.resolve(true);
    }
    sent.current = about;
    return store(async () => {
      const stored = await describeSpace(space.id, about);
      if (!stored) {
        sent.current = space.description ?? "";
      }
      return stored;
    });
  }

  return {
    describe,
    addKind: (name: string) =>
      changeBlocks(async (ids) => {
        const added = await kindId(name);
        if (added === null) {
          return null;
        }
        return ids.includes(added) ? ids : [...ids, added];
      }),
    removeKind: (typeId: string) =>
      changeBlocks((ids) =>
        Promise.resolve(ids.filter((each) => each !== typeId)),
      ),
  };
}
