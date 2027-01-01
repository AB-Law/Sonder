/** The calls for one note's map. */
import {
  linksBacklinks,
  linksCreate,
  linksOutgoing,
  linksRemove,
  linksRename,
  mapsPlace,
  mapsPositions,
  notesRead,
  type BoxPosition,
  type Link,
  type LinkKind,
  type Place,
} from "../../../api/client";
import { savesDone } from "../../../shared/pendingSaves";
import { linksSettled } from "../linkSync";
import { nameOf } from "../noteName";
import { comingIn, goingOut, type MapLink } from "./links";

export interface MapData {
  name: string;
  links: MapLink[];
  positions: BoxPosition[];
}

/** "missing" is a note with nothing stored yet. */
export type Read = MapData | "missing";

export async function readMap(noteId: string): Promise<Read | null> {
  // What was just written, and its links, may still be on their way.
  await savesDone();
  await linksSettled(noteId);
  const path = { note_id: noteId };
  const [note, outgoing, incoming, positions] = await Promise.all([
    notesRead({ path }),
    linksOutgoing({ path }),
    linksBacklinks({ path, query: { related: true } }),
    mapsPositions({ path }),
  ]);
  if (note.response?.status === 404) {
    return "missing";
  }
  if (!note.data || !outgoing.data || !incoming.data || !positions.data) {
    return null;
  }
  return {
    name: nameOf(note.data.paragraphs),
    links: [
      ...goingOut(outgoing.data, note.data.paragraphs),
      ...comingIn(incoming.data, noteId),
    ],
    positions: positions.data,
  };
}

/** A link with no paragraph: it is on the map, not in the text. */
export async function addLink(
  noteId: string,
  target: string,
  kind: LinkKind,
): Promise<Link | null> {
  const { data } = await linksCreate({
    body: {
      link_id: crypto.randomUUID(),
      from_note_id: noteId,
      to_note_id: target,
      kind,
    },
  });
  return data ?? null;
}

export async function renameLink(
  linkId: string,
  kind: LinkKind,
): Promise<boolean> {
  const { data } = await linksRename({
    path: { link_id: linkId },
    body: { kind },
  });
  return data !== undefined;
}

export async function removeLink(linkId: string): Promise<boolean> {
  const { response } = await linksRemove({ path: { link_id: linkId } });
  return response?.ok ?? false;
}

export async function placeBox(
  noteId: string,
  boxId: string,
  place: Place,
): Promise<boolean> {
  const { data } = await mapsPlace({
    path: { note_id: noteId, box_note_id: boxId },
    body: place,
  });
  return data !== undefined;
}
