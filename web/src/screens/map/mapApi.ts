/** The calls for one note's map. */
import {
  linksOutgoing,
  linksRemove,
  linksRename,
  mapsPlace,
  mapsPositions,
  notesRead,
  type BoxPosition,
  type LinkKind,
  type OutgoingLink,
  type Paragraph,
  type Place,
} from "../../api/client";

export interface MapData {
  name: string;
  links: OutgoingLink[];
  positions: BoxPosition[];
}

/** "missing" is a note with nothing stored yet. */
export type Read = MapData | "missing";

/** A note's name is its first line with words, as the backend has it. */
function nameOf(paragraphs: Paragraph[]): string {
  const first = paragraphs.find((paragraph) => paragraph.text.trim() !== "");
  return first?.text.trim().replace(/\s+/g, " ") ?? "";
}

export async function readMap(noteId: string): Promise<Read | null> {
  const path = { note_id: noteId };
  const [note, links, positions] = await Promise.all([
    notesRead({ path }),
    linksOutgoing({ path }),
    mapsPositions({ path }),
  ]);
  if (note.response?.status === 404) {
    return "missing";
  }
  if (!note.data || !links.data || !positions.data) {
    return null;
  }
  return {
    name: nameOf(note.data.paragraphs),
    links: links.data,
    positions: positions.data,
  };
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
