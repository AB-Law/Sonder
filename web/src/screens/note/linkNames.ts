/**
 * The current name of each linked note, as last read from the server. A link in
 * the text keeps the name it was made with, which a rename leaves behind.
 */
const names = new Map<string, string | null>();
const listeners = new Set<() => void>();

/** Null is a note that was removed. */
export function learnNames(found: [string, string | null][]): void {
  for (const [noteId, name] of found) {
    names.set(noteId, name);
  }
  listeners.forEach((listener) => {
    listener();
  });
}

export function onNamesChange(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Undefined for a note that has not been looked up. */
export function currentName(noteId: string): string | null | undefined {
  return names.get(noteId);
}
