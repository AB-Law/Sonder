/** The review queue's calls: what waits, what was decided, and each answer. */
import {
  foundApproveQuestion,
  foundRejectQuestion,
  foundTakeBackQuestion,
  notesFindByName,
  reviewApproveNewName,
  reviewApproveOtherNote,
  reviewItems,
  reviewMerge,
  reviewRead,
  reviewSplit,
  reviewUnpick,
  type CanMerge,
  type Decided,
  type Review,
  type Waiting,
} from "../../api/client";
import { savesDone } from "../../shared/pendingSaves";

export type { CanMerge, Decided, Review, Waiting };

export async function readReview(): Promise<Review | null> {
  await savesDone();
  return (await reviewRead()).data ?? null;
}

interface Answered {
  response?: Response | undefined;
}

async function ok(sent: Promise<Answered>): Promise<boolean> {
  return (await sent).response?.ok ?? false;
}

const question = (id: string) => ({ path: { suggestion_id: id } });

export function approve(id: string): Promise<boolean> {
  return ok(foundApproveQuestion(question(id)));
}

export function reject(id: string): Promise<boolean> {
  return ok(foundRejectQuestion(question(id)));
}

export function takeBack(id: string): Promise<boolean> {
  return ok(foundTakeBackQuestion(question(id)));
}

/** Merges the two under the newer name. */
export function approveNewName(id: string): Promise<boolean> {
  return ok(reviewApproveNewName(question(id)));
}

/**
 * Links the sentence to another note than the one asked about. Answers how to
 * undo it, or null if it did not happen.
 */
export async function approveOtherNote(
  id: string,
  noteId: string,
): Promise<(() => Promise<boolean>) | null> {
  const { data } = await reviewApproveOtherNote({
    ...question(id),
    body: { note_id: noteId },
  });
  if (!data) {
    return null;
  }
  const { picked_id, created } = data;
  if (created) {
    return () => ok(reviewUnpick({ ...question(id), body: { picked_id } }));
  }
  // That note had a question of its own, so both are asked again.
  return async () =>
    (await takeBack(picked_id)) && (picked_id === id || takeBack(id));
}

export function splitApart(itemId: string): Promise<boolean> {
  return ok(reviewSplit({ path: { entity_id: itemId } }));
}

export async function mergeable(): Promise<CanMerge[] | null> {
  return (await reviewItems()).data ?? null;
}

export function merge(keepId: string, otherId: string): Promise<boolean> {
  return ok(reviewMerge({ body: { keep_id: keepId, other_id: otherId } }));
}

export interface NoteChoice {
  id: string;
  name: string;
}

/** Notes of the same world as `from` that fit the words, without `from`. */
export async function notesLike(
  words: string,
  from: string,
): Promise<NoteChoice[] | null> {
  const { data } = await notesFindByName({
    body: { name: words, limit: 20, from_note_id: from },
  });
  return (
    data?.notes
      .filter((note) => note.id !== from)
      .map(({ id, name }) => ({ id, name: name || "Untitled note" })) ?? null
  );
}
