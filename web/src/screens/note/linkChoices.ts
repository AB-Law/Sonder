/** The rows of the @ picker: notes to link, a new note, or trying again. */
import type { Target } from "./linkApi";
import type { Targets } from "./useTargets";

export type Choice =
  | { kind: "note"; target: Target }
  | { kind: "create"; name: string }
  | { kind: "retry" };

/** Spaces and capitals do not count, as on the server. */
function plain(words: string): string {
  return words.trim().replace(/\s+/g, " ").toLowerCase();
}

/**
 * The list is a moment behind the typing, so it is narrowed to what is typed
 * now: Enter must never link a note that no longer fits.
 */
export function choicesFor(targets: Targets, words: string): Choice[] {
  if (targets.kind === "failed") {
    return [{ kind: "retry" }];
  }
  if (targets.kind === "loading") {
    return [];
  }
  const typed = plain(words);
  const fitting = targets.notes.filter((note) =>
    plain(note.name).includes(typed),
  );
  const notes: Choice[] = fitting.map((target) => ({ kind: "note", target }));
  // A new note is offered once the server has looked for these very words.
  const looked = targets.words === words;
  const same = fitting.some((note) => plain(note.name) === typed);
  // After a space with nothing found, the writer has moved on.
  const movedOn = notes.length === 0 && /\s$/.test(words);
  return looked && typed && !same && !movedOn
    ? [...notes, { kind: "create", name: words.trim() }]
    : notes;
}
