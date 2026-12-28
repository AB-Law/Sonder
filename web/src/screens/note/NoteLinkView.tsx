import { NodeViewWrapper, type ReactNodeViewProps } from "@tiptap/react";
import { useSyncExternalStore, type MouseEvent } from "react";

import { notePath, openNote } from "../../shared/noteAddress";
import { currentName, onNamesChange } from "./linkNames";
import "./links.css";

export function NoteLinkView({ node }: ReactNodeViewProps) {
  const noteId = String(node.attrs.noteId);
  const current = useSyncExternalStore(onNamesChange, () =>
    currentName(noteId),
  );
  // An emptied note keeps the old name, so the link can still be seen.
  const made = String(node.attrs.name);
  const name = current === undefined || !current ? made : current;

  const open = (event: MouseEvent) => {
    // With a modifier the browser opens it in a new tab, as for any link.
    if (!event.ctrlKey && !event.metaKey && !event.shiftKey) {
      event.preventDefault();
      openNote(noteId);
    }
  };

  return (
    <NodeViewWrapper as="span">
      {current === null ? (
        <span className="note-link-gone">
          {name} <small>(deleted)</small>
        </span>
      ) : (
        <a className="note-link" href={notePath(noteId)} onClick={open}>
          {name}
        </a>
      )}
    </NodeViewWrapper>
  );
}
