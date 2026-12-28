/** The notes that fit what is typed after @. */
import { useCallback, useEffect, useState } from "react";

import { findTargets, type Target } from "./linkApi";

/** A pause in typing, so that each letter is not a request. */
const PAUSE_MS = 150;

export type Targets =
  | { kind: "loading" }
  | { kind: "failed" }
  | { kind: "ready"; words: string; notes: Target[] };

export function useTargets(words: string | null, noteId: string) {
  const [targets, setTargets] = useState<Targets>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);

  // A closed picker forgets, so it never opens on another search's notes.
  if (words === null && targets.kind !== "loading") {
    setTargets({ kind: "loading" });
  }

  useEffect(() => {
    if (words === null) {
      return;
    }
    let wanted = true;
    const timer = window.setTimeout(() => {
      void findTargets(words.trim(), noteId).then((notes) => {
        if (wanted) {
          setTargets(
            notes ? { kind: "ready", words, notes } : { kind: "failed" },
          );
        }
      });
    }, PAUSE_MS);
    return () => {
      wanted = false;
      window.clearTimeout(timer);
    };
  }, [words, noteId, attempt]);

  const retry = useCallback(() => {
    setTargets({ kind: "loading" });
    setAttempt((count) => count + 1);
  }, []);
  return { targets, retry };
}
