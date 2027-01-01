/**
 * The savers of this tab: one for each note being written or still waiting to be
 * sent. They outlive the screen, so leaving a note never stops its sending.
 */
import {
  currentOwner,
  newKey,
  removeUnsent,
  unsentOf,
  writeUnsent,
  type Unsent,
} from "../../shared/unsentStore";
import { syncLinks } from "./linkSync";
import { NoteSaver } from "./noteSaver";

interface Held {
  owner: string | null;
  saver: NoteSaver;
}

const byNote = new Map<string, Held>();
/** The storage entries this tab is looking after. */
const mine = new Set<string>();

/**
 * Says whether no other open tab is looking after the entry. The lock is held
 * until this tab closes. A browser without locks has nothing to ask.
 */
function claim(key: string): Promise<boolean> {
  if (!("locks" in navigator)) {
    return Promise.resolve(true);
  }
  return new Promise((resolve) => {
    void navigator.locks.request(key, { ifAvailable: true }, (lock) => {
      resolve(lock !== null);
      return lock ? new Promise<never>(() => undefined) : undefined;
    });
  });
}

function make(
  noteId: string,
  key: string,
  versionId: string | null,
  kept?: Unsent,
): NoteSaver {
  const owner = currentOwner();
  mine.add(key);
  const saver = new NoteSaver({
    noteId,
    versionId,
    kept,
    keeper: {
      write: (unsent) => writeUnsent(key, unsent),
      clear: () => {
        removeUnsent(key);
      },
    },
    // Another account signing in on this tab must never send this one's text.
    maySend: () => currentOwner() === owner,
    onStored: (_words, content) => {
      void syncLinks(noteId, content);
    },
  });
  byNote.set(noteId, { owner, saver });
  return saver;
}

/** The saver this tab already has for the note, if this account made it. */
function held(noteId: string): NoteSaver | undefined {
  const found = byNote.get(noteId);
  return found?.owner === currentOwner() ? found.saver : undefined;
}

/** For an editor opening the note at `versionId`. */
export function saverFor(noteId: string, versionId: string | null): NoteSaver {
  const found = held(noteId);
  if (found && (found.busy() || found.versionId === versionId)) {
    return found;
  }
  const key = newKey(currentOwner());
  void claim(key);
  return make(noteId, key, versionId);
}

/** The text of a note that the server does not have yet, and its base. */
export function waitingText(noteId: string) {
  const saver = held(noteId);
  const content = saver?.pendingContent();
  return saver && content ? { content, versionId: saver.versionId } : null;
}

/**
 * Takes over what an earlier visit left behind, and starts sending it. Resolves
 * once a screen can ask for it, without waiting for the server.
 */
export async function sendUnsent(): Promise<void> {
  const left = unsentOf(currentOwner()).filter(([key]) => !mine.has(key));
  let sending = Promise.resolve();
  for (const [key, unsent] of left) {
    mine.add(key);
    if (await claim(key)) {
      const saver = make(unsent.noteId, key, unsent.baseId, unsent);
      // Oldest first, so that the newest text ends up as the latest.
      sending = sending.then(saver.finish);
    } else {
      mine.delete(key);
    }
  }
}

/**
 * For a note that must be read afresh, such as after choosing between two of its
 * versions. Call it only when nothing is waiting to be sent.
 */
export function forgetNote(noteId: string): void {
  discardNote(noteId);
}

/** Sends what a note still has to send, so that the bin holds all of it. */
export async function finishNote(noteId: string): Promise<void> {
  await byNote.get(noteId)?.saver.finish();
}

/** For a deleted note: drops all it still had to send, here and in other tabs. */
export function discardNote(noteId: string): void {
  byNote.get(noteId)?.saver.discard();
  byNote.delete(noteId);
  for (const [key, unsent] of unsentOf(currentOwner())) {
    if (unsent.noteId === noteId) {
      removeUnsent(key);
    }
  }
}

/** For tests: forgets every saver, and stops its timers. */
export function forgetSavers(): void {
  byNote.forEach(({ saver }) => {
    saver.stop();
  });
  byNote.clear();
  mine.clear();
}

window.addEventListener("online", () => {
  byNote.forEach(({ saver }) => {
    saver.flush();
  });
});
