import { EditorContent, useEditor, type Editor } from "@tiptap/react";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";

import { keepUntilSaved } from "../../shared/pendingSaves";
import { EXTENSIONS } from "./extensions";
import { ImageBanners } from "./ImageBanners";
import { ImageButton } from "./ImageButton";
import { LinkPicker } from "./LinkPicker";
import { openLinks } from "./linkSync";
import type { Content } from "./noteApi";
import { NoteHead } from "./NoteHead";
import { NoteLabels } from "./NoteLabels";
import { Contradictions } from "./Contradictions";
import { NoteStatusRow } from "./NoteStatusRow";
import { NoteMap } from "./map/NoteMap";
import type { OnStored } from "./noteSaver";
import { pictureHandlers } from "./pictureInput";
import { saverFor } from "./savers";
import { SaveBanners } from "./SaveStatus";
import { Toolbar } from "./Toolbar";
import { useFoundParagraph } from "./useFoundParagraph";
import { useImages } from "./useImages";
import type { PickerKeys } from "./usePickerKeys";
import { useStored } from "./useStored";
import { useRevision, useView } from "./useView";

interface Props {
  noteId: string;
  content: Content;
  versionId: string | null;
}

const TEXTBOX = {
  role: "textbox",
  "aria-multiline": "true",
  "aria-describedby": "note-keys",
};

/** Saves on a pause, and at once when the writer switches away or leaves. */
function useSaver({
  noteId,
  versionId,
  onStored,
}: Pick<Writing, "noteId" | "versionId" | "onStored">) {
  const [saver] = useState(() => saverFor(noteId, versionId));
  const [first] = useState<OnStored>(() => (words: boolean) => {
    // Once stored, a new note is like any other when its page is loaded again.
    if (window.history.state === "fresh") {
      window.history.replaceState(null, "");
    }
    onStored?.(words);
  });
  useEffect(() => saver.watch(first), [saver, first]);
  useEffect(() => {
    document.addEventListener("visibilitychange", saver.flush);
    return () => {
      document.removeEventListener("visibilitychange", saver.flush);
      keepUntilSaved(saver.finish());
    };
  }, [saver]);
  const state = useSyncExternalStore(saver.subscribe, saver.snapshot);
  return { saver, state };
}

interface Writing extends Props {
  /** What a screen reader calls the text. */
  label: string;
  /** Escape was pressed in the text: go to the toolbar. */
  onEscape: () => void;
  onStored?: ((words: boolean) => void) | undefined;
}

/** The editor and its saving, shared with the daily page. */
export function useNoteEditor(writing: Writing) {
  const { noteId, content, versionId, label, onEscape, onStored } = writing;
  const { saver, state } = useSaver({ noteId, versionId, onStored });
  // What an earlier visit left unsent is newer than what was read.
  const [waiting] = useState(() => saver.pendingContent());
  const images = useImages({ noteId, saver });
  const pickerKeys = useRef<PickerKeys>(null);
  const editor: Editor = useEditor({
    extensions: EXTENSIONS,
    content: waiting ?? content,
    // A new note starts at its title, also one stored before it was opened.
    autofocus:
      versionId === null || window.history.state === "fresh" ? "start" : false,
    editorProps: {
      attributes: { ...TEXTBOX, "aria-label": label },
      // Tab indents a list, so there has to be another way out of the text.
      handleKeyDown: (_view, event) => {
        if (pickerKeys.current?.(event)) {
          return true;
        }
        if (event.key !== "Escape") {
          return false;
        }
        onEscape();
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
  // The content is what was stored, unless the note is new or still waiting.
  useEffect(() => {
    if (versionId !== null && waiting === null) {
      openLinks(noteId, content);
    }
  }, [noteId, versionId, content, waiting]);
  const picker = (
    <LinkPicker editor={editor} noteId={noteId} keys={pickerKeys} />
  );
  return { editor, saver, state, images, picker };
}

/** Read by screen readers only. */
export function ToolbarHint() {
  return (
    <p id="note-keys" className="sr-only">
      Press Escape to move to the formatting toolbar, and again to come back.
      Type @ to link a note. Alt and Enter open the link beside the cursor.
    </p>
  );
}

export function NoteEditor({ noteId, content, versionId }: Props) {
  const toolbar = useRef<HTMLDivElement>(null);
  const { revision, stored: linksStored } = useRevision(noteId);
  const { editor, saver, state, images, picker } = useNoteEditor({
    noteId,
    content,
    versionId,
    label: "Note text",
    onStored: linksStored,
    onEscape: () => toolbar.current?.querySelector("select")?.focus(),
  });
  const stored = useStored(versionId, state.status);

  const { view, narrow, show } = useView(noteId, saver);

  useFoundParagraph(editor);

  return (
    <main className="note" data-view={view}>
      <NoteHead
        noteId={noteId}
        state={state}
        stored={stored}
        view={view}
        narrow={narrow}
        onView={show}
      />
      <SaveBanners noteId={stored ? noteId : null} state={state} />
      <ImageBanners {...images.adding} />
      <Toolbar editor={editor} ref={toolbar}>
        <ImageButton
          onPick={(files) => {
            images.add(editor, files);
          }}
        />
      </Toolbar>
      <ToolbarHint />
      <div className="note-body">
        {/* Hidden, never removed, so the text and the cursor stay. */}
        <div className="note-writing">
          {stored && <NoteLabels noteId={noteId} />}
          {stored && <NoteStatusRow noteId={noteId} />}
          {stored && <Contradictions noteId={noteId} />}
          <EditorContent editor={editor} className="note-column" />
          {picker}
        </div>
        {view !== "write" && (
          <section className="note-map" aria-label="Map of this note">
            <NoteMap noteId={noteId} revision={revision} />
          </section>
        )}
      </div>
    </main>
  );
}
