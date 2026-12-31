/** Above a note opened from a quote: the way back to the answer. */
import { ASSISTANT_ADDRESS } from "../../shared/assistantAddress";
import { goTo } from "../../shared/noteAddress";
import { useConversation } from "./conversation";

export function BackToAnswer({ noteId }: { noteId: string }) {
  const { opened } = useConversation();
  if (opened?.noteId !== noteId) {
    return null;
  }
  return (
    <p className="px-5 pt-3 text-right">
      <button
        type="button"
        className="min-h-11 cursor-pointer rounded-lg border border-control px-4 text-sm"
        onClick={() => {
          goTo(`/${ASSISTANT_ADDRESS}`, null);
        }}
      >
        ← Back to the answer
      </button>
    </p>
  );
}
