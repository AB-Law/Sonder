/**
 * The two versions screen with what it borrows from the writing screen: showing
 * text, keeping links in step and letting go of what was being saved. It is put
 * together here because one screen does not import another.
 */
import { ConflictScreen } from "./screens/conflict/ConflictScreen";
import { syncLinks } from "./screens/note/linkSync";
import { forgetNote, sendUnsent, waitingText } from "./screens/note/savers";
import { savesDone } from "./shared/pendingSaves";
import type { StoredContent } from "./shared/storedText";
import { StoredNoteText } from "./StoredNoteText";

/** Sends what is waiting, and says whether any of it is still here. */
async function stillUnsent(noteId: string): Promise<boolean> {
  await savesDone();
  await sendUnsent();
  return waitingText(noteId) !== null;
}

function kept(noteId: string, content: StoredContent): void {
  // The next visit must read the note again, not carry on from the old text.
  forgetNote(noteId);
  void syncLinks(noteId, content);
}

export function ConflictPage({ noteId }: { noteId: string }) {
  return (
    <ConflictScreen
      noteId={noteId}
      Text={StoredNoteText}
      hasUnsent={stillUnsent}
      onKept={kept}
    />
  );
}
