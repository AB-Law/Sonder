/** The list of spaces, and the form that makes one. */
import { useEffect, useRef, useState } from "react";

import type { Space } from "../../api/client";
import { useLoad } from "../../shared/useLoad";
import { listSpaces } from "./spacesApi";

export function useSpaces() {
  const { state, retry, replace } = useLoad(listSpaces);
  const [making, setMaking] = useState(false);
  const [made, setMade] = useState<Space | null>(null);
  const reveal = useRef<string | null>(null);

  // After the form has closed, the keyboard goes to the new row.
  useEffect(() => {
    if (making || reveal.current === null) {
      return;
    }
    document.getElementById(`space-${reveal.current}`)?.focus();
    reveal.current = null;
  }, [making]);

  return {
    state,
    retry,
    making,
    made,
    open: () => {
      setMade(null);
      setMaking(true);
    },
    add: (space: Space) => {
      if (state.kind !== "ready") {
        return;
      }
      const others = state.value.filter((each) => each.space.id !== space.id);
      const empty = { contents: [], latest: [], edited_at: null };
      replace([...others, { space, notes: 0, ...empty }]);
      reveal.current = space.id;
      setMade(space);
    },
    close: () => {
      setMaking(false);
    },
  };
}
