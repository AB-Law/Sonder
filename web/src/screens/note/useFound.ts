/** What AI found, kept up to date while the panel is open, and your answers. */
import { useCallback, useEffect } from "react";

import type { NoteFound } from "../../api/client";
import { useLinksChanged } from "../../shared/linksChanged";
import { useLoad } from "../../shared/useLoad";
import { readFound } from "./foundApi";
import { useAnswers } from "./useAnswers";

// AI reads a note some while after a save, and nothing tells the screen.
const AGAIN_MS = 10_000;

export function useFound(noteId: string) {
  const load = useCallback(() => readFound(noteId), [noteId]);
  const { state, retry, replace } = useLoad<NoteFound>(load);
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

  const { answers, answer, undo, failed } = useAnswers(reload);

  return { state, retry, reload, answers, answer, undo, failed };
}

export type Found = ReturnType<typeof useFound>;
