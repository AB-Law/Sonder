/**
 * A stored text shown as the editor shows it, read only. The writing screen owns
 * the editor, so screens that show old text are handed this.
 */
import { EditorContent, useEditor } from "@tiptap/react";

import { canShow, EXTENSIONS } from "./screens/note/extensions";
import type { StoredContent } from "./shared/storedText";

function Shown({ content }: { content: StoredContent }) {
  const editor = useEditor({
    extensions: EXTENSIONS,
    content,
    editable: false,
  });
  return <EditorContent editor={editor} />;
}

export function StoredNoteText({ content }: { content: StoredContent }) {
  return canShow(content) ? (
    <Shown content={content} />
  ) : (
    <p role="alert">
      This version has formatting this copy of Sonder does not know. Nothing is
      lost, and showing it here changes nothing.
    </p>
  );
}
