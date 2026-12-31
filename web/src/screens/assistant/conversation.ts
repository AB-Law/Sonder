/**
 * The one conversation of this browser tab. It is held in memory only: it stays
 * while a quoted note is open, and is gone when the page closes or you sign out.
 */
import { useSyncExternalStore } from "react";

import type { AnsweringPlace, Reason, Reply } from "../../api/client";

export interface World {
  /** Null is real life. */
  id: string | null;
  name: string;
}

export const REAL_LIFE: World = { id: null, name: "Real life" };

export type Outcome =
  | { kind: "working" }
  | { kind: "stopped" }
  | { kind: "failed" }
  | { kind: "refused"; reason: Reason; detail: string }
  | { kind: "answered"; reply: Reply };

export interface Turn {
  id: number;
  question: string;
  place: AnsweringPlace;
  /** Who was asked, as said above the answer, such as "Cloud: OpenAI". */
  who: string;
  world: string;
  outcome: Outcome;
}

export interface Conversation {
  turns: readonly Turn[];
  /** The `turn_id` to send with the next question. */
  follows: string | null;
  world: World;
  /** The place chosen in the box. Null until you choose one. */
  place: AnsweringPlace | null;
  draft: string;
  /** Another world was just chosen, so the screen says what that did. */
  switched: boolean;
  /** The quote that was opened: its note, and its link to come back to. */
  opened: { noteId: string; linkId: string } | null;
}

const EMPTY: Conversation = {
  turns: [],
  follows: null,
  world: REAL_LIFE,
  place: null,
  draft: "",
  switched: false,
  opened: null,
};

let held = EMPTY;
const listeners = new Set<() => void>();

export function conversation(): Conversation {
  return held;
}

export function change(changes: Partial<Conversation>): void {
  held = { ...held, ...changes };
  for (const listener of listeners) {
    listener();
  }
}

export function clearConversation(): void {
  change(EMPTY);
}

/** A new world is a new conversation: nothing of the old one is sent along. */
export function chooseWorld(world: World): void {
  change({ world, turns: [], follows: null, switched: true, opened: null });
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function useConversation(): Conversation {
  return useSyncExternalStore(subscribe, conversation);
}
