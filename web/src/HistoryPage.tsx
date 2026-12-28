/**
 * The history screen with what it borrows from the writing screen: showing
 * text as the editor does, and keeping links in step. It is put together here
 * because one screen does not import another.
 */
import { EditorContent, useEditor } from "@tiptap/react";

import { HistoryScreen } from "./screens/history/HistoryScreen";
import { canShow, EXTENSIONS } from "./screens/note/extensions";
import { syncLinks } from "./screens/note/linkSync";
import type { StoredContent } from "./shared/storedText";
import { unsentOf } from "./shared/unsentStore";

function Shown({ content }: { content: StoredContent }) {
  const editor = useEditor({
    extensions: EXTENSIONS,
    content,
    editable: false,
  });
  return <EditorContent editor={editor} />;
}

function Text({ content }: { content: StoredContent }) {
  return canShow(content) ? (
    <Shown content={content} />
  ) : (
    <p role="alert">
      This version has formatting this copy of Sonder does not know. It can
      still be restored, and showing it here changes nothing.
    </p>
  );
}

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
      Text={Text}
      hasUnsent={waiting}
      onRestoredContent={keepLinks}
    />
  );
}
