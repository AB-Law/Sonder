/** The search call, as the screen needs it. */
import { searchFind, type TextMatch } from "../../api/client";
import { createdBetween, type Filters } from "./filters";

/** The most the API returns at once. */
export const MOST = 50;

export async function findNotes(
  words: string,
  filters: Filters,
): Promise<TextMatch[] | null> {
  const body = {
    words,
    type_id: filters.type || null,
    ...createdBetween(filters, new Date()),
    limit: MOST,
  };
  return (await searchFind({ body })).data ?? null;
}
