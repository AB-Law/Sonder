/** Which view a note is in, and what the map needs to be true to the text. */
import { useLayoutEffect, useState } from "react";

import { keepUntilSaved } from "../../shared/pendingSaves";
import { useMediaQuery } from "../../shared/useMediaQuery";
import { openView, useViewAddress } from "../../shared/viewAddress";
import { linksSettled } from "./linkSync";
import type { NoteSaver } from "./noteSaver";

export function useView(noteId: string, saver: NoteSaver) {
  const asked = useViewAddress();
  const narrow = useMediaQuery("(max-width: 720px)");
  const view = narrow && asked === "split" ? "write" : asked;

  // A layout effect runs before the map's first read, which waits for this.
  useLayoutEffect(() => {
    if (view !== "write") {
      keepUntilSaved(saver.finish());
    }
  }, [view, saver]);

  return {
    view,
    narrow,
    show: (next: typeof view) => {
      openView(noteId, next);
    },
  };
}

/** A number that grows each time a save and its links have reached the server. */
export function useRevision(noteId: string) {
  const [revision, setRevision] = useState(0);
  const stored = () => {
    void linksSettled(noteId).then(() => {
      setRevision((count) => count + 1);
    });
  };
  return { revision, stored };
}
