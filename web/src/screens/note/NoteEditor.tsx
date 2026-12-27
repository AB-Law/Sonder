import { EditorContent, useEditor, type Editor } from "@tiptap/react";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";

import { rememberNote } from "../../shared/lastNote";
import { openHome } from "../../shared/noteAddress";
import { EXTENSIONS } from "./extensions";
import { ImageBanners } from "./ImageBanners";
import { ImageButton } from "./ImageButton";
import type { Content } from "./noteApi";
import { NoteDetails } from "./NoteDetails";
import { NoteLabels } from "./NoteLabels";
import { NoteSaver } from "./noteSaver";
import { pictureHandlers } from "./pictureInput";
import { SaveBanners, SaveLabel } from "./SaveStatus";
import { Toolbar } from "./Toolbar";
import { useFoundParagraph } from "./useFoundParagraph";
import { useImages } from "./useImages";
import { useStored } from "./useStored";

interface Props {
  noteId: string;
  content: Content;
  versionId: string | null;
}

/** Saves on a pause, and at once when the writer switches away or leaves. */
function useSaver({ noteId, versionId }: Omit<Props, "content">) {
  const [saver] = useState(
    () =>
      new NoteSaver({
        noteId,
        versionId,
        onStored: () => {
          rememberNote(noteId);
        },
      }),
  );
  useEffect(() => {
    document.addEventListener("visibilitychange", saver.flush);
    return () => {
      document.removeEventListener("visibilitychange", saver.flush);
      saver.flush();
    };
  }, [saver]);
  const state = useSyncExternalStore(saver.subscribe, saver.snapshot);
  return { saver, state };
}

export function NoteEditor({ noteId, content, versionId }: Props) {
  const { saver, state } = useSaver({ noteId, versionId });
  const stored = useStored(versionId, state.status);
  const toolbar = useRef<HTMLDivElement>(null);
  const images = useImages({ noteId, saver });
  const editor: Editor = useEditor({
    extensions: EXTENSIONS,
    content,
    autofocus: versionId === null ? "start" : false,
    editorProps: {
      attributes: {
        role: "textbox",
        "aria-multiline": "true",
        "aria-label": "Note text",
        "aria-describedby": "note-keys",
      },
      // Tab indents a list, so there has to be another way out of the text.
      handleKeyDown: (_view, event) => {
        if (event.key !== "Escape") {
          return false;
        }
        toolbar.current?.querySelector("select")?.focus();
        return true;
      },
      ...pictureHandlers(
        (files) => images.add(editor, files),
        (position) => editor.commands.setTextSelection(position),
      ),
    },
    onUpdate: ({ editor: changed }) => {
      saver.changed(changed.state.doc);
    },
  });

  useFoundParagraph(editor);

  return (
    <main className="note">
      <header className="note-head">
        <button type="button" className="note-tool" onClick={openHome}>
          ← Home
        </button>
        <SaveLabel status={state.status} />
        <NoteDetails noteId={noteId} stored={stored} />
      </header>
      <SaveBanners state={state} />
      <ImageBanners {...images.adding} />
      <Toolbar editor={editor} ref={toolbar}>
        <ImageButton
          onPick={(files) => {
            images.add(editor, files);
          }}
        />
      </Toolbar>
      <p id="note-keys" className="sr-only">
        Press Escape to move to the formatting toolbar, and again to come back.
      </p>
      <div className="note-writing">
        {stored && <NoteLabels noteId={noteId} />}
        <EditorContent editor={editor} className="note-column" />
      </div>
    </main>
  );
}
