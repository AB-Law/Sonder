/**
 * Remembers the note written in last, on this device, until there is a list of
 * notes to open one from. Only its ID is kept, never its text.
 */
const KEY = "sonder:last-note";

export function rememberNote(id: string): void {
  window.localStorage.setItem(KEY, id);
}

export function lastNote(): string | null {
  return window.localStorage.getItem(KEY);
}

export function forgetNote(id: string): void {
  if (lastNote() === id) {
    window.localStorage.removeItem(KEY);
  }
}
