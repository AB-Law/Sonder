/** The Inbox's calls: what is waiting, and sorting one thought. */
import {
  inboxSort,
  inboxWaiting,
  type Sorting,
  type WaitingThought,
} from "../../api/client";
import { groupNamed } from "../../shared/groupApi";

export type Thought = WaitingThought;

export async function waitingThoughts(): Promise<Thought[] | null> {
  return (await inboxWaiting()).data ?? null;
}

/** The IDs of a title. A resend keeps them. */
export interface TitleIds {
  version_id: string;
  paragraph_id: string;
}

export interface Choice {
  title: string;
  typeId: string;
  collectionId: string;
  /** As typed, such as "#water #cities". */
  labels: string;
}

export type Sorted = "sorted" | "gone" | "failed";

/** The names typed, each once. Capitals do not make a different one. */
export function labelNames(typed: string): string[] {
  const names = typed
    .split(/[#,]/)
    .map((name) => name.trim())
    .filter(Boolean);
  return [...new Map(names.map((name) => [name.toLowerCase(), name])).values()];
}

/** The IDs of the labels named, making the new ones. Null if one failed. */
async function labelIds(typed: string): Promise<string[] | null> {
  const ids: string[] = [];
  // One at a time, so that two new names cannot race each other.
  for (const name of labelNames(typed)) {
    const label = await groupNamed("tags", name);
    if (label === null) {
      return null;
    }
    ids.push(label.id);
  }
  return ids;
}

function asSorting(
  { title, typeId, collectionId }: Choice,
  ids: TitleIds,
  labels: string[],
): Sorting {
  const words = title.trim();
  return {
    title: words ? { words, ...ids } : null,
    type_id: typeId || null,
    collection_id: collectionId || null,
    label_ids: labels,
  };
}

export async function sortThought(
  noteId: string,
  choice: Choice,
  ids: TitleIds,
): Promise<Sorted> {
  const labels = await labelIds(choice.labels);
  if (labels === null) {
    return "failed";
  }
  const { response } = await inboxSort({
    path: { note_id: noteId },
    body: asSorting(choice, ids, labels),
  });
  if (response?.ok) {
    return "sorted";
  }
  return response?.status === 404 ? "gone" : "failed";
}
