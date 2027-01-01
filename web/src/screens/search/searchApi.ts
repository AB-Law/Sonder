/** The search call, as the screen needs it. */
import { searchFind, type SearchReply } from "../../api/client";
import { savesDone } from "../../shared/pendingSaves";
import { editedBetween, type Filters } from "./filters";

/** The most the API returns at once. */
export const MOST = 50;

export async function findNotes(
  words: string,
  filters: Filters,
): Promise<SearchReply | null> {
  await savesDone();
  const body = {
    words,
    type_id: filters.type || null,
    ...editedBetween(filters, new Date()),
    limit: MOST,
  };
  return (await searchFind({ body })).data ?? null;
}
