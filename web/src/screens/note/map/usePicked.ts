/** The link that was pressed, whose source is shown beside the map. */
import { useRef, useState } from "react";

import type { MapLink } from "./links";

export function usePicked(links: MapLink[], fallback: () => void) {
  const [id, setId] = useState<string | null>(null);
  const opener = useRef<HTMLElement | null>(null);
  const picked = links.find((each) => each.link.id === id);
  return {
    picked,
    /** The removed link takes its buttons with it, so focus moves first. */
    drop: () => {
      setId(null);
      fallback();
    },
    pick: (linkId: string, from: HTMLElement) => {
      opener.current = from;
      setId(linkId);
    },
    close: () => {
      setId(null);
      if (opener.current?.isConnected) {
        opener.current.focus();
      } else {
        fallback();
      }
    },
  };
}
