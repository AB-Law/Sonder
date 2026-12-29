/**
 * The queue as it is worked through: the question in front, the answer given to
 * the last one, and how to undo it.
 */
import { useCallback, useRef, useState } from "react";

import { useLoad } from "../../shared/useLoad";
import { readReview, type Review, type Waiting } from "./reviewApi";

/** How to take an answer back. False if it could not. */
export type Undo = () => Promise<boolean>;

export interface Said {
  words: string;
  undo?: Undo;
}

const FAILED = "That did not work. The list below is up to date.";

/** The ones skipped go to the back, in the order they were skipped. */
function inOrder(waiting: Waiting[], skipped: string[]): Waiting[] {
  const at = (card: Waiting) => skipped.indexOf(card.suggestion_id);
  return [...waiting].sort((a, b) => at(a) - at(b));
}

/** Runs one answer at a time, so that two quick presses answer one question. */
function useOneAtATime() {
  const running = useRef(false);
  return useCallback(async (work: () => Promise<void>) => {
    if (running.current) {
      return;
    }
    running.current = true;
    try {
      await work();
    } finally {
      running.current = false;
    }
  }, []);
}

function useSkipped(setSaid: (change: (old: Said[]) => Said[]) => void) {
  const [skipped, setSkipped] = useState<string[]>([]);

  function skip(id: string) {
    const before = skipped;
    setSkipped([...before.filter((each) => each !== id), id]);
    const undo = () => {
      setSkipped(before);
      return Promise.resolve(true);
    };
    setSaid((old) => [
      ...old,
      { words: "Skipped. It will come back later.", undo },
    ]);
  }

  return { skipped, skip };
}

export function useReview() {
  const { state, retry, replace } = useLoad<Review>(readReview);
  const [said, setSaid] = useState<Said[]>([]);
  const { skipped, skip } = useSkipped(setSaid);
  const once = useOneAtATime();

  const refresh = useCallback(async () => {
    const review = await readReview();
    if (review) {
      replace(review);
    }
  }, [replace]);

  /** `send` answers how to undo it, or null if it did not happen. */
  function answer(words: string, send: () => Promise<Undo | null>) {
    return once(async () => {
      const undo = await send();
      await refresh();
      setSaid((before) =>
        undo ? [...before, { words, undo }] : [{ words: FAILED }],
      );
    });
  }

  function undo() {
    return once(async () => {
      const last = said.at(-1);
      if (!last?.undo) {
        return;
      }
      const done = await last.undo();
      await refresh();
      setSaid(done ? said.slice(0, -1) : [{ words: FAILED }]);
    });
  }

  const waiting =
    state.kind === "ready" ? inOrder(state.value.waiting, skipped) : [];
  return {
    state,
    retry,
    refresh,
    waiting,
    decided: state.kind === "ready" ? state.value.decided : [],
    last: said.at(-1),
    answer,
    skip,
    undo,
  };
}

export type Queue = ReturnType<typeof useReview>;
