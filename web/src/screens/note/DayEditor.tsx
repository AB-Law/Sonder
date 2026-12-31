/** The editor for a daily page, with its toolbar and "Saved" placed outside. */
import { EditorContent } from "@tiptap/react";
import { useRef, useState } from "react";
import { createPortal, flushSync } from "react-dom";

import type { DayEditorProps } from "../../shared/dayEditor";
import { DayAbout } from "./DayAbout";
import { canShow } from "./extensions";
import { ImageBanners } from "./ImageBanners";
import { ImageButton } from "./ImageButton";
import { NoteDetails } from "./NoteDetails";
import { ToolbarHint, useNoteEditor } from "./NoteEditor";
import { SaveBanners, SaveLabel } from "./SaveStatus";
import { Toolbar } from "./Toolbar";
import { useFoundParagraph } from "./useFoundParagraph";
import "./note.css";

function Editable(props: DayEditorProps) {
  const { toolbarOpen, onOpenToolbar } = props;
  const toolbar = useRef<HTMLDivElement>(null);
  // Closed until asked for, on every day.
  const [details, setDetails] = useState(false);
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

  useFoundParagraph(editor);

  return (
    <>
      {createPortal(<DayAbout noteId={props.noteId} />, props.aboutSlot)}
      {createPortal(
        <NoteDetails
          journal={props.day}
          noteId={props.noteId}
          stored
          open={details}
          onOpen={setDetails}
        />,
        props.detailsSlot,
      )}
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
