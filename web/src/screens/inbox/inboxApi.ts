/** The Inbox's calls: what is waiting, and sorting one thought. */
import {
  inboxSort,
  inboxWaiting,
  type SortRequest,
  type WaitingThought,
} from "../../api/client";
import { groupNamed } from "../../shared/groupApi";
import { savesDone } from "../../shared/pendingSaves";

export type Thought = WaitingThought;

export async function waitingThoughts(): Promise<Thought[] | null> {
  await savesDone();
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
  spaceId: string;
  /** As typed, such as "#water #cities". */
  labels: string;
}

export type Sorted = "sorted" | "gone" | "linked" | "failed";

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
  { title, typeId, collectionId, spaceId }: Choice,
  ids: TitleIds,
  labels: string[],
): SortRequest {
  const words = title.trim();
  return {
    title: words ? { words, ...ids } : null,
    type_id: typeId || null,
    collection_id: collectionId || null,
    label_ids: labels,
    space_id: spaceId || null,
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
  if (response?.status === 409) {
    return "linked";
  }
  return response?.status === 404 ? "gone" : "failed";
}
