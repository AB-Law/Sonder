/**
 * The thought being written. It stays while the box is closed, so cancelling or
 * a failed save loses no words.
 */
import { useEffect, useRef, useState } from "react";

import type { NewNote } from "../../api/client";
import { currentOwner } from "../../shared/unsentStore";
import { keepThought } from "../../shared/unsentThoughts";
import { asNote, sendThought, type Reply } from "./captureApi";

export type Status =
  "idle" | "empty" | "saving" | Exclude<Reply, "saved" | "away">;

interface Unsent {
  words: string;
  note: NewNote;
}

function warn(event: BeforeUnloadEvent) {
  event.preventDefault();
}

/** Has the browser ask before closing the window would lose the words. */
function useLeaveWarning(waiting: boolean) {
  useEffect(() => {
    if (!waiting) {
      return;
    }
    window.addEventListener("beforeunload", warn);
    return () => {
      window.removeEventListener("beforeunload", warn);
    };
  }, [waiting]);
}

/** Sends it, or keeps it on this device if nothing answers. */
async function store(note: NewNote) {
  const reply = await sendThought(note);
  if (reply !== "away") {
    return reply;
  }
  return keepThought(currentOwner(), note) ? "kept" : "failed";
}

export function useCapture(onStored: (where: "saved" | "kept") => void) {
  const [words, setWords] = useState("");
  const [status, setStatus] = useState<Status>("idle");
  const unsent = useRef<Unsent | null>(null);
  const sending = useRef(false);
  useLeaveWarning(words.trim() !== "");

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
    const reply = await store(unsent.current.note);
    sending.current = false;
    if (reply !== "saved" && reply !== "kept") {
      setStatus(reply);
      return;
    }
    unsent.current = null;
    setWords("");
    setStatus("idle");
    onStored(reply);
  }

  return { words, status, write, save: () => void save() };
}
