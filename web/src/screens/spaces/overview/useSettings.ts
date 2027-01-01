/** Stores a change to a space's settings, then reads the space again. */
import { useRef, useState } from "react";

import type { Space, Switches } from "../../../api/client";
import { storableText } from "../../../shared/storable";
import { readOverview, type Overview } from "./overviewApi";
import { renameSpace, setSwitches } from "./settingsApi";
import { useContents } from "./useContents";

export function useSettings(space: Space, onStored: (fresh: Overview) => void) {
  const [problem, setProblem] = useState("");
  // Changes are sent one after another, so none is lost or overtaken.
  const queue = useRef(Promise.resolve(true));
  const sentName = useRef(space.name);

  async function reread(): Promise<void> {
    const fresh = await readOverview(space.id);
    if (fresh !== null && fresh !== "missing") {
      onStored(fresh);
    }
  }

  function store(change: () => Promise<boolean>): Promise<boolean> {
    queue.current = queue.current.then(async () => {
      setProblem("");
      const stored = await change();
      if (stored) {
        await reread();
      } else {
        setProblem("That was not saved. Try again.");
      }
      return stored;
    });
    return queue.current;
  }

  function rename(typed: string): Promise<boolean> {
    const name = storableText(typed).trim();
    if (!name) {
      setProblem("Give it a name first.");
      return Promise.resolve(false);
    }
    if (name === sentName.current) {
      return queue.current;
    }
    sentName.current = name;
    return store(async () => {
      const stored = await renameSpace(space.id, name);
      if (!stored) {
        sentName.current = space.name;
      }
      return stored;
    });
  }

  return {
    ...useContents(space, store),
    problem,
    reread,
    rename,
    flip: (switches: Required<Switches>) =>
      store(() => setSwitches(space.id, switches)),
    forget: () => {
      setProblem("");
    },
  };
}

export type Settings = ReturnType<typeof useSettings>;
