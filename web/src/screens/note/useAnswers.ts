/** Your answers to what AI found: sent in order, shown in place, and undone. */
import { useRef, useState } from "react";

import { announceLinksChanged } from "../../shared/linksChanged";

export interface Answer {
  /** The row it takes the place of. */
  key: string;
  at: number;
  words: string;
  /** A note to open, if the answer made one. */
  made?: string;
  undo?: () => Promise<boolean>;
}

export interface Answering {
  key: string;
  at: number;
  /** Null if it could not be done. */
  run: () => Promise<Omit<Answer, "key" | "at"> | null>;
}

const NOT_SAVED = "That was not saved. Try again.";

/**
 * Answers are sent one at a time and in the order pressed. A second press of the
 * same button is left out while the first is on its way.
 */
function useTurns() {
  const [failed, setFailed] = useState("");
  const last = useRef(Promise.resolve());
  const waiting = useRef(new Set<string>());

  function inTurn(key: string, work: () => Promise<boolean>) {
    if (waiting.current.has(key)) {
      return;
    }
    waiting.current.add(key);
    last.current = last.current.then(async () => {
      setFailed("");
      if (!(await work())) {
        setFailed(NOT_SAVED);
      }
      waiting.current.delete(key);
    });
  }
  return { inTurn, failed };
}

/** `reload` reads the list again after an undo. */
export function useAnswers(reload: () => Promise<void>) {
  const [answers, setAnswers] = useState<Answer[]>([]);
  const { inTurn, failed } = useTurns();

  const answer = ({ key, at, run }: Answering) => {
    inTurn(key, async () => {
      const done = await run();
      if (!done) {
        return false;
      }
      setAnswers((before) => [...before, { key, at, ...done }]);
      announceLinksChanged("panel");
      return true;
    });
  };

  const undo = (answered: Answer) => {
    inTurn(`undo:${answered.key}`, async () => {
      if (!(await answered.undo?.())) {
        return false;
      }
      await reload();
      setAnswers((before) => before.filter((one) => one !== answered));
      announceLinksChanged("panel");
      return true;
    });
  };

  return { answers, answer, undo, failed };
}
