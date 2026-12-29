/** The search call, as the screen needs it. */
import { searchFind, type SearchReply } from "../../api/client";
import { editedBetween, type Filters } from "./filters";

/** The most the API returns at once. */
export const MOST = 50;

export async function findNotes(
  words: string,
  filters: Filters,
): Promise<SearchReply | null> {
  const body = {
    words,
    type_id: filters.type || null,
    ...editedBetween(filters, new Date()),
    limit: MOST,
  };
  const reply = (await searchFind({ body })).data;
  // Matches by meaning are left out until the screen can label them (issue 155).
  return reply?.notes.filter((note) => note.matched_by === "words") ?? null;
}
