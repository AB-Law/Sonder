/** What is waiting, kept up to date as thoughts are captured and sorted. */
import { useCallback } from "react";

import { useOnCaptured } from "../../shared/inboxAddress";
import { useLoad } from "../../shared/useLoad";
import { waitingThoughts } from "./inboxApi";

export function useInbox() {
  const { state, retry, replace } = useLoad(waitingThoughts);

  // Reads again without the loading state, so the list does not blink.
  const refresh = useCallback(() => {
    void waitingThoughts().then((thoughts) => {
      if (thoughts) {
        replace(thoughts);
      }
    });
  }, [replace]);
  useOnCaptured(refresh);

  function remove(noteId: string) {
    if (state.kind === "ready") {
      replace(state.value.filter((thought) => thought.note_id !== noteId));
    }
  }

  return { state, retry, refresh, remove };
}
