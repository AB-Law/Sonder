/** What is typed and chosen, and what the backend finds for it. */
import { useCallback, useEffect, useState } from "react";

import { useLoad } from "../../shared/useLoad";
import { remember, remembered, type Asked } from "./remembered";
import { findNotes } from "./searchApi";

/** How long typing has to stop before searching. */
const PAUSE_MS = 250;

/**
 * `start` is what the box holds at first, and `keep` is told what it holds, so
 * that Back can show it again. The box over a screen keeps nothing.
 */
export function useSearch(
  start: () => Asked = remembered,
  keep: (asked: Asked) => void = remember,
) {
  const [asked, setAsked] = useState<Asked>(start);
  const [sent, setSent] = useState(asked);

  useEffect(() => {
    keep(asked);
    const timer = setTimeout(() => {
      setSent(asked);
    }, PAUSE_MS);
    return () => {
      clearTimeout(timer);
    };
  }, [asked, keep]);

  const load = useCallback(async () => {
    const words = sent.words.trim();
    if (!words) {
      return { words, notes: [], meaning: "not_used" as const };
    }
    const reply = await findNotes(words, sent.filters);
    return reply && { words, ...reply };
  }, [sent]);
  const { state, retry } = useLoad(load);

  const now = useCallback(() => {
    setSent(asked);
  }, [asked]);
  return { asked, setAsked, state, retry, now };
}
