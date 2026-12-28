import { useCallback, useEffect, useState } from "react";

import type { NoteAddress } from "../../shared/noteAddress";
import { savesDone } from "../../shared/pendingSaves";
import { canShow, NEW_NOTE } from "./extensions";
import { readNote, type Content } from "./noteApi";
import { sendUnsent, waitingText } from "./savers";

export type NoteState =
  | { kind: "loading" }
  | { kind: "ready"; content: Content; versionId: string | null }
  | { kind: "missing" }
  | { kind: "unsupported" }
  | { kind: "failed" };

async function open({ id, fresh }: NoteAddress): Promise<NoteState> {
  await savesDone();
  await sendUnsent();
  // Text still waiting is newer than the server's, and needs no connection.
  const waiting = waitingText(id);
  if (waiting && canShow(waiting.content)) {
    return { kind: "ready", ...waiting };
  }
  const read = await readNote(id);
  // Nothing can be stored under a fresh ID, so writing need not wait.
  if (read.kind !== "found" && fresh) {
    return { kind: "ready", content: NEW_NOTE, versionId: null };
  }
  if (read.kind !== "found") {
    return read;
  }
  const { content, id: versionId } = read.version;
  return canShow(content)
    ? { kind: "ready", content, versionId }
    : { kind: "unsupported" };
}

export function useNote(address: NoteAddress) {
  const [note, setNote] = useState<NoteState>({ kind: "loading" });

  const load = useCallback(() => {
    void open(address).then(setNote);
  }, [address]);
  useEffect(load, [load]);

  const retry = () => {
    setNote({ kind: "loading" });
    load();
  };
  return { note, retry };
}
