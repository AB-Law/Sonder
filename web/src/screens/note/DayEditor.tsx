/** The editor for a daily page, with its toolbar and "Saved" placed outside. */
import { EditorContent } from "@tiptap/react";
import { useRef } from "react";
import { createPortal, flushSync } from "react-dom";

import type { DayEditorProps } from "../../shared/dayEditor";
import { canShow } from "./extensions";
import { ImageBanners } from "./ImageBanners";
import { ImageButton } from "./ImageButton";
import { ToolbarHint, useNoteEditor } from "./NoteEditor";
import { SaveBanners, SaveLabel } from "./SaveStatus";
import { Toolbar } from "./Toolbar";
import "./note.css";

function Editable(props: DayEditorProps) {
  const { toolbarOpen, onOpenToolbar } = props;
  const toolbar = useRef<HTMLDivElement>(null);
  const { editor, state, images, picker } = useNoteEditor({
    noteId: props.noteId,
    content: props.content,
    versionId: props.versionId,
    label: "Page text",
    onStored: props.onStored,
    onEscape: () => {
      // A closed toolbar has to be on the page before it can take focus.
      flushSync(onOpenToolbar);
      toolbar.current?.querySelector("select")?.focus();
    },
  });

  return (
    <>
      {createPortal(<SaveLabel state={state} />, props.statusSlot)}
      {createPortal(
        <div className="contents" hidden={!toolbarOpen}>
          <Toolbar editor={editor} ref={toolbar}>
            <ImageButton
              onPick={(files) => {
                images.add(editor, files);
              }}
            />
          </Toolbar>
        </div>,
        props.toolbarSlot,
      )}
      <SaveBanners noteId={props.noteId} state={state} />
      <ImageBanners {...images.adding} />
      <ToolbarHint />
      <EditorContent editor={editor} />
      {picker}
    </>
  );
}

export function DayEditor(props: DayEditorProps) {
  if (!canShow(props.content)) {
    return (
      <p role="alert">
        This page has formatting this version of Sonder does not know. It was
        not changed.
      </p>
    );
  }
  return <Editable {...props} />;
}
