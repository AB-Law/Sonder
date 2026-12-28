/** Tells the rest of the screen that who may read a note was changed. */
import type { PrivacyDetail } from "../../api/client";

const CHANGED = "sonder:privacy";

interface Change {
  noteId: string;
  privacy: PrivacyDetail;
}

class PrivacyEvent extends Event {
  readonly change: Change;

  constructor(change: Change) {
    super(CHANGED);
    this.change = change;
  }
}

export function tellPrivacy(noteId: string, privacy: PrivacyDetail): void {
  window.dispatchEvent(new PrivacyEvent({ noteId, privacy }));
}

/** Calls `onChange` for each change to one note. Answers how to stop. */
export function onPrivacy(
  noteId: string,
  onChange: (privacy: PrivacyDetail) => void,
): () => void {
  function told(event: Event) {
    if (event instanceof PrivacyEvent && event.change.noteId === noteId) {
      onChange(event.change.privacy);
    }
  }
  window.addEventListener(CHANGED, told);
  return () => {
    window.removeEventListener(CHANGED, told);
  };
}
