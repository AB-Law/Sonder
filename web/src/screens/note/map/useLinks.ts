/** Adding, renaming and removing links, and saying whether that worked. */
import { useRef } from "react";

import type { Link, LinkKind } from "../../../api/client";
import { announceLinksChanged } from "../../../shared/linksChanged";
import type { Target } from "../linkApi";
import type { MapLink } from "./links";
import { addLink, removeLink, renameLink } from "./mapApi";

export const SAVED = "Saved";
export const NOT_SAVED = "That was not saved. Try again.";
const ALREADY = "That link is already on the map.";

type Change = (links: MapLink[]) => MapLink[];
/** The change to show, or the words for why there is none. */
type Outcome = Change | string;

export interface LinkChanges {
  rename: (linkId: string, kind: LinkKind) => void;
  remove: (linkId: string) => void;
}

export type AddTarget = Pick<Target, "noteId" | "name">;

interface Options {
  noteId: string;
  /** The links as the backend has them now. */
  current: () => MapLink[];
  /** Puts the change on the screen once the backend has it. */
  apply: (change: Change) => void;
  say: (words: string) => void;
}

async function added(
  { noteId, current }: Options,
  target: AddTarget,
  kind: LinkKind,
): Promise<Outcome> {
  const there = current().some(
    ({ link, incoming }) =>
      !incoming && link.to_note_id === target.noteId && link.kind === kind,
  );
  if (there) {
    return ALREADY;
  }
  const link = await addLink(noteId, target.noteId, kind);
  return link
    ? (links) => [
        // A read of the map may have brought it already.
        ...links.filter((each) => each.link.id !== link.id),
        {
          link,
          otherId: target.noteId,
          otherName: target.name,
          incoming: false,
          source: { kind: "none" },
        },
      ]
    : NOT_SAVED;
}

/** As the backend keeps a renamed link: AI's becomes yours, out of the text. */
function asYours(each: MapLink, kind: LinkKind): MapLink {
  const link: Link = { ...each.link, kind };
  return link.origin === "ai"
    ? {
        ...each,
        link: { ...link, origin: "you", passage_id: null },
        source: { kind: "none" },
      }
    : { ...each, link };
}

async function renamed(linkId: string, kind: LinkKind): Promise<Outcome> {
  if (!(await renameLink(linkId, kind))) {
    return NOT_SAVED;
  }
  return (links) =>
    links.map((each) => (each.link.id === linkId ? asYours(each, kind) : each));
}

async function removed(linkId: string): Promise<Outcome> {
  return (await removeLink(linkId))
    ? (links) => links.filter((each) => each.link.id !== linkId)
    : NOT_SAVED;
}

export function useLinks(options: Options) {
  const last = useRef(Promise.resolve());

  // One at a time, so the screen ends up as the backend does.
  function send(sent: () => Promise<Outcome>) {
    last.current = last.current.then(async () => {
      const outcome = await sent();
      if (typeof outcome === "string") {
        options.say(outcome);
        return;
      }
      options.apply(outcome);
      options.say(SAVED);
      announceLinksChanged("map");
    });
  }

  const changes: LinkChanges = {
    rename: (linkId, kind) => {
      send(() => renamed(linkId, kind));
    },
    remove: (linkId) => {
      send(() => removed(linkId));
    },
  };
  const add = (target: AddTarget, kind: LinkKind) => {
    send(() => added(options, target, kind));
  };
  return { changes, add };
}
