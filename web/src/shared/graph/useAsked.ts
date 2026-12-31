/**
 * Reads a graph a page at a time, narrowed by the filters. The last one read
 * stays up while the next is read, so that the search box and filters are not
 * taken from under the person using them.
 */
import { useCallback, useState } from "react";

import { useLoad, type Loaded } from "../useLoad";
import { NO_FILTERS, type Filters } from "./filters";

/** `read` must keep its identity between renders, as with useLoad. */
export function useAsked<Value>(
  read: (after: number, filters: Filters) => Promise<Value | null>,
) {
  const [asked, setAsked] = useState({ after: 0, filters: NO_FILTERS });
  const load = useCallback(async () => {
    const value = await read(asked.after, asked.filters);
    return value === null ? null : { value, filters: asked.filters };
  }, [read, asked]);
  const { state, retry } = useLoad(load);
  type Answer = Extract<typeof state, { kind: "ready" }>["value"];
  const [last, setLast] = useState<Answer | null>(null);
  if (state.kind === "ready" && state.value !== last) {
    setLast(state.value);
  }
  const shown: Loaded<Answer> =
    state.kind === "loading" && last !== null
      ? { kind: "ready", value: last }
      : state;
  return {
    ...asked,
    /** `filters` in its value are those the value was read with. */
    state: shown,
    retry,
    showPage: (after: number) => {
      setAsked({ after, filters: asked.filters });
    },
    /** Other filters start again from the first page. */
    narrow: (filters: Filters) => {
      setAsked({ after: 0, filters });
    },
  };
}
