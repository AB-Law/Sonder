/** The two calls, with each reply turned into what the screen needs. */
import {
  notesChoose,
  notesWaiting,
  type Conflict,
  type Version,
} from "../../api/client";

export type { Conflict, Version };

/** "none" has nothing to choose. Null is no answer. */
export type Found = Conflict | "none" | "missing";

export async function readConflict(noteId: string): Promise<Found | null> {
  const { data, response } = await notesWaiting({ path: { note_id: noteId } });
  if (response?.status === 404) {
    return "missing";
  }
  if (data === undefined) {
    return null;
  }
  return data ?? "none";
}

/** Kept unchanged until it is answered, so a resend is recognised. */
export interface ChoiceRequest {
  latestId: string;
  otherId: string;
  keepId: string;
  versionId: string;
}

export type ChoiceReply =
  | { kind: "kept"; version: Version }
  /** The note has moved on, so the two on screen are out of date. */
  | { kind: "changed" }
  | { kind: "failed" };

export async function sendChoice(
  noteId: string,
  request: ChoiceRequest,
): Promise<ChoiceReply> {
  const { data, response } = await notesChoose({
    path: { note_id: noteId },
    body: {
      latest_id: request.latestId,
      other_id: request.otherId,
      keep_id: request.keepId,
      version_id: request.versionId,
    },
  });
  if (data) {
    return { kind: "kept", version: data };
  }
  return { kind: response?.status === 409 ? "changed" : "failed" };
}
