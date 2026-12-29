/** The rows of the @ picker: notes to link, a new note, or trying again. */
import type { Target } from "./linkApi";
import type { Targets } from "./useTargets";

export type Choice =
  | { kind: "note"; target: Target }
  | { kind: "create"; name: string; spaceId: string | null }
  | { kind: "retry" };

/** Spaces and capitals do not count, as on the server. */
function plain(words: string): string {
  return words.trim().replace(/\s+/g, " ").toLowerCase();
}

/** The new note offered, once the server has looked for these very words. */
function creating(
  found: Extract<Targets, { kind: "ready" }>,
  words: string,
  fitting: Target[],
): Choice[] {
  const typed = plain(words);
  const same = fitting.some(
    (note) => !note.realLife && plain(note.name) === typed,
  );
  // After a space with nothing found, the writer has moved on.
  const movedOn = fitting.length === 0 && /\s$/.test(words);
  return found.words === words && typed && !same && !movedOn
    ? [{ kind: "create", name: words.trim(), spaceId: found.spaceId }]
    : [];
}

/**
 * The list is a moment behind the typing, so it is narrowed to what is typed
 * now: Enter must never link a note that no longer fits.
 *
 * Real life notes come last, after a new note, and only once the server has
 * looked for these very words, so that Enter does not pick one by chance.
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
  const row = (target: Target): Choice => ({ kind: "note", target });
  const own = fitting.filter((note) => !note.realLife);
  const looked = targets.words === words && typed !== "";
  const real = looked ? fitting.filter((note) => note.realLife) : [];
  return [
    ...own.map(row),
    ...creating(targets, words, fitting),
    ...real.map(row),
  ];
}
