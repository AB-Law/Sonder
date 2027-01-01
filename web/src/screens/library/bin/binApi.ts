/** Reading the bin, and taking a note out of it one way or the other. */
import {
  binAllNotes,
  binDestroy,
  binRestore,
  type BinList,
} from "../../../api/client";

export async function readBin(): Promise<BinList | null> {
  const { data } = await binAllNotes();
  return data ?? null;
}

/** Whether its journal day has another page by now, or what went wrong. */
export async function restore(
  noteId: string,
): Promise<{ dayTaken: boolean } | { problem: string }> {
  const { data } = await binRestore({ path: { note_id: noteId } });
  return data
    ? { dayTaken: data.day_taken }
    : { problem: "That was not restored. Try again." };
}

/** "" once it is gone for good. */
export async function destroy(noteId: string): Promise<string> {
  const { response } = await binDestroy({ path: { note_id: noteId } });
  return response?.ok ? "" : "That was not deleted. Try again.";
}
