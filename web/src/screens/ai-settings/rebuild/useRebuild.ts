/** What the screen shows, how it follows the reading, and each decision. */
import { useCallback, useEffect, useRef, useState } from "react";

import {
  accept,
  discard,
  goOn,
  readRebuild,
  start,
  type Choice,
  type Found,
} from "./rebuildApi";

export const NOT_DONE = "That did not work. Sonder is not answering.";

/** How often the screen asks how far the reading is. */
export const EVERY_MS = 4000;

export type View =
  | Found
  | { kind: "loading" }
  | { kind: "failed" }
  | { kind: "accepted"; answers: number; questions: number };

/** Why the start is shown again. */
export type Ended = "cancelled" | "kept" | null;

/**
 * Keeps the view up to date. An answer that arrives after something newer was
 * asked for is dropped, so a slow one cannot bring back a cancelled reading.
 */
function useView() {
  const [view, setView] = useState<View>({ kind: "loading" });
  const asked = useRef(0);

  const show = useCallback((next: View) => {
    asked.current += 1;
    setView(next);
  }, []);

  const read = useCallback(async (before?: Found) => {
    const mine = (asked.current += 1);
    const found = await readRebuild(before);
    if (mine === asked.current) {
      // A missed answer while following leaves what was there.
      setView(found ?? before ?? { kind: "failed" });
    }
  }, []);

  return { view, show, read };
}

type Read = ReturnType<typeof useView>["read"];

/** Starting, going on and throwing away: one change, then read again. */
function useChanges(read: Read) {
  const [ended, setEnded] = useState<Ended>(null);
  const [problem, setProblem] = useState("");

  async function change(done: Promise<boolean>, why: Ended = null) {
    setProblem("");
    const worked = await done;
    if (worked) {
      setEnded(why);
    } else {
      setProblem(NOT_DONE);
    }
    await read();
    return worked;
  }

  return {
    ended,
    problem,
    start: (choice: Choice) => change(start(choice)),
    goOn: () => change(goOn()),
    /** Throws the new results away. */
    drop: (why: NonNullable<Ended>) => change(discard(), why),
  };
}

export function useRebuild() {
  const { view, show, read } = useView();
  const changes = useChanges(read);

  useEffect(() => {
    void read();
  }, [read]);

  useEffect(() => {
    if (view.kind !== "reading") {
      return;
    }
    const timer = window.setTimeout(() => void read(view), EVERY_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [view, read]);

  return {
    ...changes,
    view,
    retry: () => {
      show({ kind: "loading" });
      void read();
    },
    accept: async () => {
      if (view.kind !== "compare") {
        return false;
      }
      const { answers_kept: answers, new: after } = view.comparison;
      const worked = await accept();
      if (worked) {
        show({ kind: "accepted", answers, questions: after.questions });
      } else {
        await read();
      }
      return worked;
    },
  };
}

export type Rebuild = ReturnType<typeof useRebuild>;
