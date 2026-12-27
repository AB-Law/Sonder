/**
 * Which parts of a text to mark. The API sends plain text, so the words are
 * found again here: whole words, in any case, as the search matches them.
 */
export interface Part {
  text: string;
  found: boolean;
}

/** A quoted phrase or a single word, each maybe left out with a minus. */
const TERM = /(-?)(?:"([^"]*)"?|([^\s"]+))/g;
const WORD = /[\p{L}\p{M}\p{N}]+/gu;
const BETWEEN = "[^\\p{L}\\p{M}\\p{N}]+";

function patternFor(query: string): RegExp | null {
  const phrases = [...query.matchAll(TERM)].flatMap(
    ([, minus, quoted, plain]) => {
      const words = (quoted ?? plain ?? "").match(WORD);
      const skipped = minus === "-" || plain?.toLowerCase() === "or";
      return words && !skipped ? [words.join(BETWEEN)] : [];
    },
  );
  if (phrases.length === 0) {
    return null;
  }
  // Longest first, so a phrase wins over one of its own words.
  const any = phrases.sort((a, b) => b.length - a.length).join("|");
  return new RegExp(
    `(?<![\\p{L}\\p{M}\\p{N}])(${any})(?![\\p{L}\\p{M}\\p{N}])`,
    "giu",
  );
}

export function parts(text: string, query: string): Part[] {
  const pattern = patternFor(query);
  const pieces = pattern ? text.split(pattern) : [text];
  // Splitting on a group puts what matched at the odd places.
  return pieces
    .map((piece, index) => ({ text: piece, found: index % 2 === 1 }))
    .filter((part) => part.text !== "");
}
