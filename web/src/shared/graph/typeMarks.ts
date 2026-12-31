/**
 * A mark for each type: letters no other type has, which tell types apart
 * without colour, in a shape that only helps and may repeat.
 */
export const SHAPES = [
  "circle",
  "square",
  "diamond",
  "hexagon",
  "triangle",
  "pentagon",
] as const;

export interface Mark {
  /** Empty for a note with no type. */
  letters: string;
  shape: (typeof SHAPES)[number];
}

export const NO_TYPE: Mark = { letters: "", shape: "circle" };

/** The shapes the design gives these; others are worked out from the name. */
const DESIGNED: Partial<Record<string, Mark["shape"]>> = {
  Person: "circle",
  Place: "square",
  Book: "diamond",
  Idea: "hexagon",
  Question: "triangle",
};

function shapeOf(name: string): Mark["shape"] {
  let sum = 0;
  for (const letter of name) {
    sum += letter.codePointAt(0) ?? 0;
  }
  return DESIGNED[name] ?? SHAPES[sum % SHAPES.length] ?? "circle";
}

/** "Pl", then "Pa" and so on, then three letters, then a number. */
function lettersFor(name: string, taken: Set<string>): string {
  const [first = "?", ...rest] = Array.from(name.replace(/\s+/g, ""));
  const start = first.toUpperCase();
  const pairs = rest.map((letter) => start + letter.toLowerCase());
  const threes = rest
    .slice(1)
    .map((letter) => start + (rest[0] ?? "").toLowerCase() + letter);
  const free = [...pairs, ...threes, start].find((one) => !taken.has(one));
  if (free) {
    return free;
  }
  let number = 2;
  while (taken.has(`${start}${String(number)}`)) {
    number += 1;
  }
  return `${start}${String(number)}`;
}

/** One mark for each name. The same names in the same order mark the same. */
export function typeMarks(names: string[]): Map<string, Mark> {
  const marks = new Map<string, Mark>();
  const taken = new Set<string>();
  for (const name of names) {
    if (!marks.has(name)) {
      const letters = lettersFor(name, taken);
      taken.add(letters);
      marks.set(name, { letters, shape: shapeOf(name) });
    }
  }
  return marks;
}
