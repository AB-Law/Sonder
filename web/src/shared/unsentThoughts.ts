/**
 * Thoughts captured while nothing answered, kept in the browser's storage until
 * the server has them. Each names the account that wrote it, as unsent notes do.
 */
import type { NewNote } from "../api/client";

const PREFIX = "sonder:thought:";

function prefixOf(account: string | null): string {
  return `${PREFIX}${encodeURIComponent(account ?? "")}:`;
}

/** False if the browser would not keep it, such as when its storage is full. */
export function keepThought(account: string | null, note: NewNote): boolean {
  try {
    const key = `${prefixOf(account)}${note.note_id}`;
    window.localStorage.setItem(key, JSON.stringify(note));
    return true;
  } catch {
    return false;
  }
}

function isNote(value: unknown): value is NewNote {
  return (
    typeof value === "object" &&
    value !== null &&
    "note_id" in value &&
    "version_id" in value &&
    "content" in value
  );
}

/** An entry that cannot be read is left where it is, never removed. */
function read(key: string): NewNote | null {
  try {
    const value: unknown = JSON.parse(window.localStorage.getItem(key) ?? "");
    return isNote(value) ? value : null;
  } catch {
    return null;
  }
}

function keysOf(account: string | null): string[] {
  const prefix = prefixOf(account);
  return Object.keys(window.localStorage).filter((key) =>
    key.startsWith(prefix),
  );
}

export function thoughtsOf(account: string | null): NewNote[] {
  return keysOf(account).flatMap((key) => {
    const note = read(key);
    return note ? [note] : [];
  });
}

export function removeThought(account: string | null, noteId: string): void {
  window.localStorage.removeItem(`${prefixOf(account)}${noteId}`);
}

export function forgetThoughtsOf(account: string | null): void {
  keysOf(account).forEach((key) => {
    window.localStorage.removeItem(key);
  });
}
