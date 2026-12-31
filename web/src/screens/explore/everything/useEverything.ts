/** What is asked of everything: filters, pages and the open group. */
import { useCallback, useState } from "react";

import type { ClusterMatch } from "../../../api/client";
import { NO_FILTERS, type Filters } from "../../../shared/graph/filters";
import { useKept } from "../../../shared/graph/useAsked";
import { readEverything, type Asked } from "./everythingApi";

const START: Asked = { filters: NO_FILTERS, after: 0, open: null, move: null };

export function useEverything() {
  const [asked, setAsked] = useState(START);
  const load = useCallback(() => readEverything(asked), [asked]);
  const { state, retry } = useKept(load);
  return {
    state,
    retry,
    /** Other filters start again from the first pages. */
    narrow: (filters: Filters) => {
      const open = asked.open && { id: asked.open.id, after: 0 };
      setAsked({ filters, after: 0, open, move: null });
    },
    showGroups: (after: number) => {
      setAsked({ ...asked, after, open: null, move: null });
    },
    open: (id: string) => {
      setAsked({ ...asked, open: { id, after: 0 }, move: "opened" });
    },
    showNotes: (id: string, after: number) => {
      setAsked({ ...asked, open: { id, after }, move: null });
    },
    close: (id: string) => {
      setAsked({ ...asked, open: null, move: { closed: id } });
    },
    /** Opens the group of a note found by name, on the page that draws it. */
    reveal: (found: ClusterMatch, drawnGroups: string[]) => {
      // So that closing it shows it among the groups.
      const after = drawnGroups.includes(found.group_id)
        ? asked.after
        : found.group_after;
      const open = { id: found.group_id, after: found.after };
      setAsked({ ...asked, after, open, move: null });
    },
  };
}

export type Controls = ReturnType<typeof useEverything>;
