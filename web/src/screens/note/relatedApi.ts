/** The calls for one note's related notes. */
import {
  aiLocalStatus,
  aiRetry,
  relatedListRelated,
  relatedPutBack,
  type ListedRelated,
  type NoteRelated,
} from "../../api/client";
import { savesDone } from "../../shared/pendingSaves";
import { removeAiLink } from "./foundApi";
import { allLinksSettled } from "./linkSync";

export interface Related extends NoteRelated {
  /** AI is waiting, and the model on this computer is not there to wait for. */
  localOff: boolean;
}

export async function readRelated(noteId: string): Promise<Related | null> {
  await savesDone();
  await allLinksSettled();
  const { data } = await relatedListRelated({ path: { note_id: noteId } });
  if (!data) {
    return null;
  }
  if (data.state !== "waiting") {
    return { ...data, localOff: false };
  }
  const local = await aiLocalStatus();
  return {
    ...data,
    localOff: !!local.data && local.data.state !== "running",
  };
}

/** "Not related": the pair is not suggested again. */
export const notRelated = (one: ListedRelated) => removeAiLink(one.link_id);

export async function relateAgain(
  noteId: string,
  one: ListedRelated,
): Promise<boolean> {
  const { note_id: to_note_id, reason, here, there } = one;
  const { response } = await relatedPutBack({
    path: { note_id: noteId },
    body: { to_note_id, reason, here, there },
  });
  return response?.ok ?? false;
}

export async function lookAgain(noteId: string): Promise<boolean> {
  const { response } = await aiRetry({
    body: { note_id: noteId, task: "relate_notes" },
  });
  return response?.ok ?? false;
}
