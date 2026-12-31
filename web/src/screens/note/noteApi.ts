/** The note calls, with each reply turned into what the screen cares about. */
import {
  notesCreate,
  notesRead,
  notesSave,
  type Version,
} from "../../api/client";
import { storableContent } from "../../shared/storable";
import type { SaveRequest } from "../../shared/unsentStore";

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

export type SaveReply =
  /** `conflict`: another text was stored that this one was not written from. */
  | { kind: "saved"; conflict: boolean }
  /** Worth sending again: nothing answered, or the sign-in ran out. */
  | { kind: "offline" }
  | { kind: "signed-out" }
  /** A hosted account with no room left. Sent again once there is. */
  | { kind: "full" }
  /** The app will never accept this one. */
  | { kind: "refused" };

const REFUSALS = new Set([404, 409, 422]);

function failure(response: Response | undefined): SaveReply {
  if (response?.status === 401) {
    return { kind: "signed-out" };
  }
  if (response?.status === 507) {
    return { kind: "full" };
  }
  return { kind: REFUSALS.has(response?.status ?? 0) ? "refused" : "offline" };
}

export async function sendSave(request: SaveRequest): Promise<SaveReply> {
  const { noteId, versionId, basedOnId } = request;
  // Cleaned here, so that text kept from an earlier visit is cleaned too.
  const content = storableContent(request.content);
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
