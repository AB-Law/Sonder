/** The calls for what AI found in one note. */
import {
  aiRetry,
  foundPutItemBack,
  foundPutLinkBack,
  foundApproveQuestion,
  foundRead,
  foundRejectItem,
  foundRejectQuestion,
  foundTakeBackQuestion,
  linksCreate,
  linksRemove,
  privacyChoose,
  type ListedItem,
  type ListedLink,
  type NoteFound,
} from "../../api/client";
import { savesDone } from "../../shared/pendingSaves";
import { createTarget, findTargets } from "./linkApi";
import { allLinksSettled } from "./linkSync";

export async function readFound(noteId: string): Promise<NoteFound | null> {
  // What was just typed, and its links, may still be on their way.
  await savesDone();
  await allLinksSettled();
  const { data } = await foundRead({ path: { note_id: noteId } });
  return data ?? null;
}

/** Removing an AI link also records that you rejected it. */
export async function removeAiLink(linkId: string): Promise<boolean> {
  const { response } = await linksRemove({ path: { link_id: linkId } });
  return response?.ok ?? false;
}

export async function putLinkBack(
  noteId: string,
  link: Pick<ListedLink, "to_note_id" | "kind" | "passage_id">,
): Promise<boolean> {
  const { to_note_id, kind, passage_id } = link;
  const { response } = await foundPutLinkBack({
    path: { note_id: noteId },
    body: { to_note_id, kind, passage_id },
  });
  return response?.ok ?? false;
}

/** One rejection covers every place the note mentions the item. */
export async function rejectItem(item: ListedItem): Promise<boolean> {
  const [first] = item.places;
  if (!first) {
    return false;
  }
  const { response } = await foundRejectItem({
    path: { mention_id: first.mention_id },
  });
  return response?.ok ?? false;
}

export async function putItemBack(
  noteId: string,
  item: ListedItem,
): Promise<boolean> {
  const { response } = await foundPutItemBack({
    path: { note_id: noteId },
    body: item,
  });
  return response?.ok ?? false;
}

export interface MadeNote {
  noteId: string;
  /** False if a private sentence's note could not be marked private. */
  private: boolean;
}

/**
 * A note named after the item, in this note's world, linked from it. A name
 * out of private words makes an equally private note. Null if it failed.
 */
export async function makeNote(
  noteId: string,
  item: ListedItem,
): Promise<MadeNote | null> {
  const world = await findTargets(item.name, noteId);
  const made = world && (await createTarget(item.name, world.spaceId));
  if (!made) {
    return null;
  }
  let kept = true;
  if (item.level !== "cloud_allowed") {
    const { response } = await privacyChoose({
      path: { note_id: made },
      body: { setting: item.level },
    });
    kept = response?.ok ?? false;
  }
  const { response } = await linksCreate({
    body: {
      link_id: crypto.randomUUID(),
      from_note_id: noteId,
      to_note_id: made,
    },
  });
  return response?.ok ? { noteId: made, private: kept } : null;
}

export async function readAgain(noteId: string): Promise<boolean> {
  const { response } = await aiRetry({
    body: { note_id: noteId, task: "read_and_link" },
  });
  return response?.ok ?? false;
}

/** "Is this your note?" A yes links the sentence to it, a no is not asked again. */
export async function answerQuestion(
  suggestionId: string,
  yes: boolean,
): Promise<boolean> {
  const send = yes ? foundApproveQuestion : foundRejectQuestion;
  const { response } = await send({ path: { suggestion_id: suggestionId } });
  return response?.ok ?? false;
}

export async function takeBackAnswer(suggestionId: string): Promise<boolean> {
  const { response } = await foundTakeBackQuestion({
    path: { suggestion_id: suggestionId },
  });
  return response?.ok ?? false;
}
