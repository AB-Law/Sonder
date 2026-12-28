/**
 * What was searched for is kept with the browser's history entry, so Back from
 * a note shows the same results. It is not in the address.
 */
import { NO_FILTERS, toWhen, type Filters } from "./filters";

export interface Asked {
  words: string;
  filters: Filters;
}

function text(from: object, key: string): string {
  const value: unknown = Object.entries(from).find(
    ([name]) => name === key,
  )?.[1];
  return typeof value === "string" ? value : "";
}

export function remembered(): Asked {
  const state: unknown = window.history.state;
  if (typeof state !== "object" || state === null) {
    return { words: "", filters: NO_FILTERS };
  }
  return {
    words: text(state, "words"),
    filters: {
      type: text(state, "type"),
      when: toWhen(text(state, "when")),
      from: text(state, "from"),
      to: text(state, "to"),
    },
  };
}

export function remember({ words, filters }: Asked): void {
  window.history.replaceState({ words, ...filters }, "");
}
