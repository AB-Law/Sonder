/** What is typed and chosen, and what the backend finds for it. */
import { useCallback, useEffect, useState } from "react";

import { useLoad } from "../../shared/useLoad";
import { remember, remembered, type Asked } from "./remembered";
import { findNotes } from "./searchApi";

/** How long typing has to stop before searching. */
const PAUSE_MS = 250;

export function useSearch() {
  const [asked, setAsked] = useState<Asked>(remembered);
  const [sent, setSent] = useState(asked);

  useEffect(() => {
    remember(asked);
    const timer = setTimeout(() => {
      setSent(asked);
    }, PAUSE_MS);
    return () => {
      clearTimeout(timer);
    };
  }, [asked]);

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
