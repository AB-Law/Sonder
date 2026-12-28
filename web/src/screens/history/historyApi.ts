/** The history calls, with each reply turned into what the screen needs. */
import {
  notesHistory,
  notesReadVersion,
  notesRestore,
  type Version,
  type VersionSummary,
} from "../../api/client";
import { savesDone } from "../../shared/pendingSaves";

export type { Version, VersionSummary };

export interface History {
  /** Newest first, and never empty. */
  versions: [VersionSummary, ...VersionSummary[]];
  current: Version;
}

export async function readVersion(
  noteId: string,
  versionId: string,
): Promise<Version | null> {
  const { data } = await notesReadVersion({
    path: { note_id: noteId, version_id: versionId },
  });
  return data ?? null;
}

/** "missing" is a note that is not there. Null is no answer. */
export async function readHistory(
  noteId: string,
): Promise<History | "missing" | null> {
  // What was just typed belongs in the list.
  await savesDone();
  const { data, response } = await notesHistory({ path: { note_id: noteId } });
  if (response?.status === 404) {
    return "missing";
  }
  const [newest, ...older] = data ?? [];
  if (!newest) {
    return null;
  }
  const current = await readVersion(noteId, newest.id);
  return current && { versions: [newest, ...older], current };
}

/** Kept unchanged until it is answered, so a resend is recognised. */
export interface RestoreRequest {
  noteId: string;
  fromId: string;
  versionId: string;
  basedOnId: string;
}

export interface Restored {
  content: Version["content"];
  /** Another text arrived that was not on screen. It is kept too. */
  unseen: boolean;
}

export async function sendRestore(
  request: RestoreRequest,
): Promise<Restored | null> {
  const { noteId, fromId, versionId, basedOnId } = request;
  const { data } = await notesRestore({
    path: { note_id: noteId, version_id: fromId },
    body: { version_id: versionId, based_on_id: basedOnId },
  });
  return data
    ? { content: data.version.content, unseen: data.unseen !== null }
    : null;
}
