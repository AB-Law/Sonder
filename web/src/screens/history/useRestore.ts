/** Restoring a version, and what to say about it afterwards. */
import { useRef, useState } from "react";

import { savesDone } from "../../shared/pendingSaves";

import type { Content } from "../../shared/blocks";
import { sendRestore, type RestoreRequest } from "./historyApi";

export interface Outcome {
  message: string;
  failed: boolean;
  /** The version restoring made, and the one that was current before it. */
  restored?: { id: string; beforeId: string };
}

const UNSEEN =
  "Restored. The note was also changed somewhere else, and that text is kept in this list.";

const WAITING =
  "This note has writing that has not reached Sonder yet. Restore once it has been sent.";

interface Writing {
  noteId: string;
  /** True while this browser holds text the server has not had. */
  hasUnsent: () => boolean;
}

export function useRestore(
  { noteId, hasUnsent }: Writing,
  onRestored: (content: Content) => void,
) {
  const [outcome, setOutcome] = useState<Outcome>({
    message: "",
    failed: false,
  });
  const [busy, setBusy] = useState(false);
  const unanswered = useRef<RestoreRequest | null>(null);

  async function restore(fromId: string, currentId: string) {
    await savesDone();
    if (hasUnsent()) {
      setOutcome({ message: WAITING, failed: true });
      return;
    }
    const last = unanswered.current;
    const request =
      last?.fromId === fromId && last.basedOnId === currentId
        ? last
        : {
            noteId,
            fromId,
            versionId: crypto.randomUUID(),
            basedOnId: currentId,
          };
    unanswered.current = request;
    setBusy(true);
    setOutcome((before) => ({
      ...before,
      message: "Restoring…",
      failed: false,
    }));
    const done = await sendRestore(request);
    setBusy(false);
    if (!done) {
      setOutcome({
        message: "That was not restored. Try again.",
        failed: true,
      });
      return;
    }
    unanswered.current = null;
    setOutcome({
      message: done.unseen
        ? UNSEEN
        : "Restored as a new version. Nothing was lost.",
      failed: false,
      restored: { id: request.versionId, beforeId: request.basedOnId },
    });
    onRestored(done.content);
  }

  return { outcome, busy, restore };
}
