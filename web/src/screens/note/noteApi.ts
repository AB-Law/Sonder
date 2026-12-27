/** The note calls, with each reply turned into what the screen cares about. */
import {
  notesCreate,
  notesRead,
  notesSave,
  type Version,
} from "../../api/client";

export type Content = Version["content"];

export type Read =
  | { kind: "found"; version: Version }
  | { kind: "missing" }
  | { kind: "failed" };

export async function readNote(noteId: string): Promise<Read> {
  const { data, response } = await notesRead({ path: { note_id: noteId } });
  if (data) {
    return { kind: "found", version: data.version };
  }
  return { kind: response?.status === 404 ? "missing" : "failed" };
}

/** One save, kept unchanged until it is answered, so a resend is recognised. */
export interface SaveRequest {
  noteId: string;
  versionId: string;
  /** Null for a note that is not stored yet. */
  basedOnId: string | null;
  content: Content;
}

export type SaveReply =
  /** `conflict`: another text was stored that this one was not written from. */
  | { kind: "saved"; conflict: boolean }
  /** Worth sending again: nothing answered, or the sign-in ran out. */
  | { kind: "offline" }
  | { kind: "signed-out" }
  /** The app will never accept this one. */
  | { kind: "refused" };

const REFUSALS = new Set([404, 409, 422]);

function failure(response: Response | undefined): SaveReply {
  if (response?.status === 401) {
    return { kind: "signed-out" };
  }
  return { kind: REFUSALS.has(response?.status ?? 0) ? "refused" : "offline" };
}

export async function sendSave(request: SaveRequest): Promise<SaveReply> {
  const { noteId, versionId, basedOnId, content } = request;
  if (basedOnId === null) {
    const { data, response } = await notesCreate({
      body: { note_id: noteId, version_id: versionId, content },
    });
    return data ? { kind: "saved", conflict: false } : failure(response);
  }
  const { data, response } = await notesSave({
    path: { note_id: noteId },
    body: { version_id: versionId, based_on_id: basedOnId, content },
  });
  return data
    ? { kind: "saved", conflict: data.unseen !== null }
    : failure(response);
}
