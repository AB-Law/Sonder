/** Your views on a topic, kept up to date while the panel is open. */
import { useCallback, useEffect } from "react";

import type { DatedView } from "../../api/client";
import { useLoad } from "../../shared/useLoad";
import { readTopicViews } from "./topicViewApi";
import { useAnswers } from "./useAnswers";

// AI reads notes some while after a save, and nothing tells the screen.
const AGAIN_MS = 10_000;

export function useTopicViews(noteId: string) {
  const load = useCallback(() => readTopicViews(noteId), [noteId]);
  const { state, retry, replace } = useLoad<readonly DatedView[]>(load);

  // What is on screen stays if a later read fails.
  const reload = useCallback(async () => {
    const views = await readTopicViews(noteId);
    if (views) {
      replace(views);
    }
  }, [noteId, replace]);

  useEffect(() => {
    const timer = window.setInterval(() => void reload(), AGAIN_MS);
    return () => {
      window.clearInterval(timer);
    };
  }, [reload]);

  return { state, retry, ...useAnswers(reload) };
}
