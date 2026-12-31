/** The calls for the possible contradictions on a note. */
import {
  contradictionsDismissContradiction,
  contradictionsOnNote,
  contradictionsTakeBackDismissal,
  type ShownContradiction,
} from "../../api/client";
import { savesDone } from "../../shared/pendingSaves";

export async function readContradictions(
  noteId: string,
): Promise<readonly ShownContradiction[] | null> {
  // A line just rewritten must not still be called a contradiction.
  await savesDone();
  const { data } = await contradictionsOnNote({ path: { note_id: noteId } });
  return data ?? null;
}

/** "Not a contradiction". */
export async function dismiss(id: string): Promise<boolean> {
  const path = { contradiction_id: id };
  const { response } = await contradictionsDismissContradiction({ path });
  return response?.ok ?? false;
}

export async function takeBack(id: string): Promise<boolean> {
  const path = { contradiction_id: id };
  const { response } = await contradictionsTakeBackDismissal({ path });
  return response?.ok ?? false;
}
