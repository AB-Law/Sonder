/** Renaming and removing the links, and saying whether that worked. */
import { useRef } from "react";

import type { OutgoingLink } from "../../api/client";
import type { LinkChanges } from "./LinkRow";
import { removeLink, renameLink } from "./mapApi";

export const SAVED = "Saved";
export const NOT_SAVED = "That was not saved. Try again.";

type Change = (links: OutgoingLink[]) => OutgoingLink[];

interface Options {
  /** Puts the change on the screen once the backend has it. */
  apply: (change: Change) => void;
  say: (words: string) => void;
}

export function useLinks({ apply, say }: Options): LinkChanges {
  const last = useRef(Promise.resolve());

  // One at a time, so the screen ends up as the backend does.
  function send(sent: () => Promise<boolean>, change: Change) {
    last.current = last.current.then(async () => {
      const saved = await sent();
      if (saved) {
        apply(change);
      }
      say(saved ? SAVED : NOT_SAVED);
    });
  }

  return {
    rename: (linkId, kind) => {
      send(
        () => renameLink(linkId, kind),
        (links) =>
          links.map((each) =>
            each.link.id === linkId
              ? { ...each, link: { ...each.link, kind } }
              : each,
          ),
      );
    },
    remove: (linkId) => {
      send(
        () => removeLink(linkId),
        (links) => links.filter((each) => each.link.id !== linkId),
      );
    },
  };
}
