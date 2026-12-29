/** What AI found, kept up to date while the panel is open, and your answers. */
import { useCallback, useEffect, useRef, useState } from "react";

import type { NoteFound } from "../../api/client";
import {
  announceLinksChanged,
  useLinksChanged,
} from "../../shared/linksChanged";
import { useLoad } from "../../shared/useLoad";
import { readFound } from "./foundApi";

// AI reads a note some while after a save, and nothing tells the screen.
const AGAIN_MS = 10_000;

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

export function useFound(noteId: string) {
  const load = useCallback(() => readFound(noteId), [noteId]);
  const { state, retry, replace } = useLoad<NoteFound>(load);
  const [answers, setAnswers] = useState<Answer[]>([]);
  const { inTurn, failed } = useTurns();

  // What is on screen stays if a later read fails.
  const reload = useCallback(async () => {
    const found = await readFound(noteId);
    if (found) {
      replace(found);
    }
  }, [noteId, replace]);

  useEffect(() => {
    const timer = window.setInterval(() => void reload(), AGAIN_MS);
    return () => {
      window.clearInterval(timer);
    };
  }, [reload]);
  useLinksChanged("panel", reload);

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

  return { state, retry, reload, answers, answer, undo, failed };
}

export type Found = ReturnType<typeof useFound>;
