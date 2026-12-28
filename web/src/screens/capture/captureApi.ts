/** Sends a thought to the Inbox. */
import { inboxCapture, type NewNote } from "../../api/client";
import { storableText } from "../../shared/storable";

export type Reply = "saved" | "signed-out" | "failed";

/** One thought as it is sent. A resend keeps its IDs, so it is stored once. */
export function asNote(words: string): NewNote {
  const content = storableText(words)
    .split("\n")
    .map((line) => ({
      type: "paragraph",
      attrs: { id: crypto.randomUUID() },
      ...(line && { content: [{ type: "text", text: line }] }),
    }));
  return {
    note_id: crypto.randomUUID(),
    version_id: crypto.randomUUID(),
    content: { type: "doc", content },
  };
}

export async function sendThought(note: NewNote): Promise<Reply> {
  const { data, response } = await inboxCapture({ body: note });
  if (data) {
    return "saved";
  }
  return response?.status === 401 ? "signed-out" : "failed";
}
