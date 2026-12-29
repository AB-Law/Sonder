/**
 * The connections as they are answered: which list shows, the last answer, and
 * how to take it back.
 */
import { useCallback, useEffect, useRef, useState } from "react";

import { useLoad } from "../../../shared/useLoad";
import {
  choose,
  readMe,
  type Connection,
  type ConnectionChoice,
} from "./meApi";

export type View = "new" | "kept";

export interface Said {
  words: string;
  undo?: { id: string; to: ConnectionChoice };
}

const SAID = {
  kept: "Kept. You can find it under Kept.",
  rejected: "Rejected. It will not be suggested again.",
} as const;
const FAILED = "That did not work. The list below is up to date.";
/** How often the list is read again while AI is still looking. */
const AGAIN_MS = 5000;

/**
 * Without AI on this computer the page offers nothing new from private notes.
 * What you kept stays.
 */
export function listOf(
  view: View,
  connections: Connection[],
  localRuns: boolean,
): Connection[] {
  const state = view === "new" ? "suggested" : "kept";
  return connections.filter(
    (one) =>
      one.state === state &&
      (view === "kept" || localRuns || one.level !== "local_only"),
  );
}

export function useConnections() {
  const { state, retry, replace } = useLoad(readMe);
  const [said, setSaid] = useState<Said | null>(null);
  const running = useRef(false);

  const refresh = useCallback(async () => {
    const me = await readMe();
    if (me) {
      replace(me);
    }
  }, [replace]);

  const waiting = state.kind === "ready" && state.value.waiting;
  useEffect(() => {
    if (!waiting) {
      return;
    }
    const timer = window.setInterval(() => void refresh(), AGAIN_MS);
    return () => {
      window.clearInterval(timer);
    };
  }, [waiting, refresh]);

  /** One answer at a time, so that two quick presses answer one. */
  async function send(id: string, to: ConnectionChoice, then: Said | null) {
    if (running.current) {
      return;
    }
    running.current = true;
    try {
      const done = await choose(id, to);
      await refresh();
      setSaid(done ? then : { words: FAILED });
    } finally {
      running.current = false;
    }
  }

  function answer(one: Connection, to: "kept" | "rejected") {
    const back = one.state === "kept" ? "kept" : "suggested";
    void send(one.connection_id, to, {
      words: SAID[to],
      undo: { id: one.connection_id, to: back },
    });
  }

  function undo() {
    if (said?.undo) {
      void send(said.undo.id, said.undo.to, null);
    }
  }

  return { state, retry, said, answer, undo };
}
