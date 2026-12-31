/** What is chosen, and where the focus goes back to when it is closed. */
import { useRef, useState } from "react";

import type { OnPick, Picked } from "../../shared/graph/model";

export function usePicked() {
  const [picked, setPicked] = useState<Picked | null>(null);
  const opener = useRef<HTMLElement | null>(null);
  const pick: OnPick = (chosen, from) => {
    opener.current = from;
    setPicked(chosen);
  };
  return {
    picked,
    pick,
    close: () => {
      setPicked(null);
      if (opener.current?.isConnected) {
        opener.current.focus();
      }
    },
  };
}
