/** The notes that link to one note, and what each says around the link. */
import { linksBacklinks, notesRead, type Backlink } from "../../api/client";
import { savesDone } from "../../shared/pendingSaves";
import { allLinksSettled } from "./linkSync";
import { nameOf } from "./noteName";

export interface Source {
  noteId: string;
  name: string;
  /** Null for a link made on the map, or whose paragraph has gone. */
  passage: { id: string; text: string } | null;
  journal: boolean;
  editedAt: string;
  /** The AI link, if AI made every link from this note. */
  aiLink: Backlink["link"] | null;
}

export interface LinkedHere {
  /** The open note's name, to pick out in what the others say. */
  name: string;
  sources: Source[];
}

/** One entry for each note, with a paragraph if any of its links has one. */
function bySource(links: Backlink[]): Source[] {
  const sources = new Map<string, Source>();
  const yours = new Set(
    links
      .filter(({ link }) => link.origin !== "ai")
      .map(({ link }) => link.from_note_id),
  );
  for (const backlink of links) {
    const { link, source_name, passage_text } = backlink;
    const noteId = link.from_note_id;
    if (sources.get(noteId)?.passage) {
      continue;
    }
    const passage =
      link.passage_id && passage_text
        ? { id: link.passage_id, text: passage_text }
        : null;
    sources.set(noteId, {
      noteId,
      name: source_name,
      passage,
      journal: backlink.source_is_journal,
      editedAt: backlink.source_edited_at,
      aiLink: yours.has(noteId) ? null : link,
    });
  }
  return [...sources.values()];
}

export async function readLinkedHere(
  noteId: string,
): Promise<LinkedHere | null> {
  // A link just written in another note may still be on its way.
  await savesDone();
  await allLinksSettled();
  const path = { note_id: noteId };
  const [note, links] = await Promise.all([
    notesRead({ path }),
    linksBacklinks({ path }),
  ]);
  if (!note.data || !links.data) {
    return null;
  }
  return {
    name: nameOf(note.data.paragraphs),
    sources: bySource(links.data),
  };
}
