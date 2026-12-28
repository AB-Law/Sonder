/** Sends one choice at a time, and says how it went. */
import { useRef, useState } from "react";

import type { StoredContent } from "../../shared/storedText";
import { sendChoice, type ChoiceRequest, type Conflict } from "./conflictApi";

export type Side = "latest" | "other";

export interface Outcome {
  kept: Side | null;
  problem: string | null;
  busy: boolean;
}

const UNSENT =
  "Your latest writing has not reached Sonder yet. Open the note, wait until it says Saved, then choose.";
const CHANGED = "The note changed while you were choosing. Look again.";
const FAILED = "That was not saved. Both versions are safe. Try again.";

interface Options {
  noteId: string;
  hasUnsent: (noteId: string) => Promise<boolean>;
  onKept: (noteId: string, content: StoredContent) => void;
  /** Reads the two versions again. */
  reload: () => void;
}

export function useChoose({ noteId, hasUnsent, onKept, reload }: Options) {
  const [outcome, setOutcome] = useState<Outcome>({
    kept: null,
    problem: null,
    busy: false,
  });
  const last = useRef<ChoiceRequest | null>(null);

  /** The same choice as before keeps its ID, so it is stored once. */
  function requestFor(conflict: Conflict, keep: Side): ChoiceRequest {
    const keepId = conflict[keep].id;
    const before = last.current;
    const same =
      before?.keepId === keepId &&
      before.latestId === conflict.latest.id &&
      before.otherId === conflict.other.id;
    const request = same
      ? before
      : {
          latestId: conflict.latest.id,
          otherId: conflict.other.id,
          keepId,
          versionId: crypto.randomUUID(),
        };
    last.current = request;
    return request;
  }

  async function send(conflict: Conflict, keep: Side): Promise<Outcome> {
    if (await hasUnsent(noteId)) {
      return { kept: null, problem: UNSENT, busy: false };
    }
    const reply = await sendChoice(noteId, requestFor(conflict, keep));
    if (reply.kind === "kept") {
      onKept(noteId, reply.version.content);
      reload();
      return { kept: keep, problem: null, busy: false };
    }
    if (reply.kind === "changed") {
      reload();
      return { kept: null, problem: CHANGED, busy: false };
    }
    return { kept: null, problem: FAILED, busy: false };
  }

  function choose(conflict: Conflict, keep: Side): void {
    if (outcome.busy) {
      return;
    }
    setOutcome({ kept: null, problem: null, busy: true });
    void send(conflict, keep).then(setOutcome);
  }

  return { outcome, choose };
}
