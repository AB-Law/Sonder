/** Related notes, kept up to date while the panel is open. */
import { useCallback, useEffect } from "react";

import { useLinksChanged } from "../../shared/linksChanged";
import { useLoad } from "../../shared/useLoad";
import { readRelated, type Related } from "./relatedApi";
import { useAnswers } from "./useAnswers";

// AI compares notes some while after a save, and nothing tells the screen.
const AGAIN_MS = 10_000;

export function useRelated(noteId: string) {
  const load = useCallback(() => readRelated(noteId), [noteId]);
  const { state, retry, replace } = useLoad<Related>(load);

  // What is on screen stays if a later read fails.
  const reload = useCallback(async () => {
    const related = await readRelated(noteId);
    if (related) {
      replace(related);
    }
  }, [noteId, replace]);

  useEffect(() => {
    const timer = window.setInterval(() => void reload(), AGAIN_MS);
    return () => {
      window.clearInterval(timer);
    };
  }, [reload]);
  useLinksChanged("panel", reload);

  return { state, retry, reload, ...useAnswers(reload) };
}
