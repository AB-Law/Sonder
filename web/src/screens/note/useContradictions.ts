/** A note's possible contradictions, kept up to date while it is open. */
import { useCallback, useEffect } from "react";

import type { ShownContradiction } from "../../api/client";
import { onStatusChosen } from "../../shared/noteStatus";
import { useLoad } from "../../shared/useLoad";
import { readContradictions } from "./contradictionApi";
import { useAnswers } from "./useAnswers";

// AI compares notes some while after a save, and nothing tells the screen.
const AGAIN_MS = 10_000;

export function useContradictions(noteId: string) {
  const load = useCallback(() => readContradictions(noteId), [noteId]);
  const { state, replace } = useLoad<readonly ShownContradiction[]>(load);

  // What is on screen stays if a later read fails.
  const reload = useCallback(async () => {
    const found = await readContradictions(noteId);
    if (found) {
      replace(found);
    }
  }, [noteId, replace]);

  useEffect(() => {
    const timer = window.setInterval(() => void reload(), AGAIN_MS);
    // A draft or discarded note hides its warnings at once.
    const stop = onStatusChosen(() => void reload());
    return () => {
      window.clearInterval(timer);
      stop();
    };
  }, [reload]);

  return { state, reload, ...useAnswers(reload) };
}
