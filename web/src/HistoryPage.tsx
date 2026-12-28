/**
 * The history screen with what it borrows from the writing screen: showing
 * text as the editor does, and keeping links in step. It is put together here
 * because one screen does not import another.
 */
import { HistoryScreen } from "./screens/history/HistoryScreen";
import { syncLinks } from "./screens/note/linkSync";
import type { StoredContent } from "./shared/storedText";
import { unsentOf } from "./shared/unsentStore";
import { StoredNoteText } from "./StoredNoteText";

function keepLinks(noteId: string, content: StoredContent): void {
  void syncLinks(noteId, content);
}

export function HistoryPage(props: { noteId: string; email: string }) {
  const { noteId, email } = props;
  // Writing still waiting here would arrive on top of what was restored.
  const waiting = () =>
    unsentOf(email).some(([, unsent]) => unsent.noteId === noteId);
  return (
    <HistoryScreen
      noteId={noteId}
      Text={StoredNoteText}
      hasUnsent={waiting}
      onRestoredContent={keepLinks}
    />
  );
}
