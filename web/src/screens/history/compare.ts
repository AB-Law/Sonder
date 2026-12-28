/** What restoring would change, paragraph by paragraph. */
import { blocksOf, type Content } from "./blocks";

export type Change = "same" | "back" | "gone";

export interface Run {
  change: Change;
  blocks: unknown[];
}

type Table = number[][];

function at(table: Table, a: number, b: number): number {
  return table[a]?.[b] ?? 0;
}

/** The length of the longest shared order of blocks, from each pair of places. */
function shared(old: string[], now: string[]): Table {
  const table = Array.from({ length: old.length + 1 }, () =>
    new Array<number>(now.length + 1).fill(0),
  );
  for (let a = old.length - 1; a >= 0; a--) {
    const row = table[a] ?? [];
    for (let b = now.length - 1; b >= 0; b--) {
      row[b] =
        old[a] === now[b]
          ? 1 + at(table, a + 1, b + 1)
          : Math.max(at(table, a + 1, b), at(table, a, b + 1));
    }
  }
  return table;
}

function add(runs: Run[], change: Change, block: unknown): void {
  const last = runs.at(-1);
  if (last?.change === change) {
    last.blocks.push(block);
  } else {
    runs.push({ change, blocks: [block] });
  }
}

interface Texts {
  old: string[];
  now: string[];
  table: Table;
}

/** Which way to go on from place `i` of the old text and `j` of the current. */
function step({ old, now, table }: Texts, i: number, j: number): Change {
  if (i >= old.length) {
    return "gone";
  }
  if (j >= now.length) {
    return "back";
  }
  if (old[i] === now[j]) {
    return "same";
  }
  return at(table, i + 1, j) >= at(table, i, j + 1) ? "back" : "gone";
}

/** "back" is only in the old version, and "gone" only in the current one. */
export function compare(old: Content, now: Content): Run[] {
  const before = blocksOf(old);
  const after = blocksOf(now);
  const a = before.map((block) => JSON.stringify(block));
  const b = after.map((block) => JSON.stringify(block));
  const texts = { old: a, now: b, table: shared(a, b) };
  const runs: Run[] = [];
  let i = 0;
  let j = 0;
  while (i < a.length || j < b.length) {
    const change = step(texts, i, j);
    add(runs, change, change === "gone" ? after[j] : before[i]);
    i += change === "gone" ? 0 : 1;
    j += change === "back" ? 0 : 1;
  }
  return runs;
}
