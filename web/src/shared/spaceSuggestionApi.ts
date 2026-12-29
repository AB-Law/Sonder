/** The space Sonder thinks a note belongs to, and saying no to it. */
import {
  spacesDismissSuggestion,
  spacesSuggestSpace,
  type SuggestedSpace,
} from "../api/client";

export type { SuggestedSpace };

/** Null when it is not sure, or could not be asked. */
export async function suggestedSpace(
  noteId: string,
): Promise<SuggestedSpace | null> {
  const { data } = await spacesSuggestSpace({ path: { note_id: noteId } });
  return data?.space ?? null;
}

export async function dismissSuggestion(
  noteId: string,
  spaceId: string,
): Promise<boolean> {
  const path = { note_id: noteId, space_id: spaceId };
  return (await spacesDismissSuggestion({ path })).response?.ok === true;
}
