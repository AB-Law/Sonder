/**
 * The thought being written. It stays while the box is closed, so cancelling or
 * a failed save loses no words.
 */
import { useRef, useState } from "react";

import type { NewNote } from "../../api/client";
import { asNote, sendThought, type Reply } from "./captureApi";

export type Status = "idle" | "empty" | "saving" | Exclude<Reply, "saved">;

interface Unsent {
  words: string;
  note: NewNote;
}

export function useCapture(onSaved: () => void) {
  const [words, setWords] = useState("");
  const [status, setStatus] = useState<Status>("idle");
  const unsent = useRef<Unsent | null>(null);
  const sending = useRef(false);

  function write(next: string) {
    setWords(next);
    setStatus("idle");
  }

  async function save() {
    const thought = words.trim();
    if (!thought) {
      setStatus("empty");
      return;
    }
    if (sending.current) {
      return;
    }
    sending.current = true;
    setStatus("saving");
    // The same words go again under the same IDs, so they are stored once.
    if (unsent.current?.words !== thought) {
      unsent.current = { words: thought, note: asNote(thought) };
    }
    const reply = await sendThought(unsent.current.note);
    sending.current = false;
    if (reply !== "saved") {
      setStatus(reply);
      return;
    }
    unsent.current = null;
    setWords("");
    setStatus("idle");
    onSaved();
  }

  return { words, status, write, save: () => void save() };
}
