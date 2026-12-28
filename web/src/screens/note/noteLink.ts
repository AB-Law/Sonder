/** A link to another note, inside the text. It holds the note's ID. */
import { mergeAttributes, Node, type Editor } from "@tiptap/core";
import type { Node as DocumentNode } from "@tiptap/pm/model";
import { ReactNodeViewRenderer } from "@tiptap/react";

import { notePath, openNote } from "../../shared/noteAddress";
import { NoteLinkView } from "./NoteLinkView";

export const NOTE_LINK = "noteLink";

const NOTE_ID =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

/** The link just before or after the cursor, or the chosen one. */
function linkAtCursor(editor: Editor): DocumentNode | undefined {
  const { $from } = editor.state.selection;
  return (
    [$from.nodeAfter, $from.nodeBefore].find(
      (node) => node?.type.name === NOTE_LINK,
    ) ?? undefined
  );
}

export const NoteLink = Node.create({
  name: NOTE_LINK,
  group: "inline",
  inline: true,
  atom: true,

  addAttributes() {
    return {
      noteId: { default: "", rendered: false },
      name: { default: "", rendered: false },
    };
  },

  parseHTML() {
    return [
      {
        tag: "a[data-note-id]",
        getAttrs: (element) => {
          const noteId = element.getAttribute("data-note-id") ?? "";
          const name = element.textContent;
          return NOTE_ID.test(noteId) ? { noteId, name } : false;
        },
      },
    ];
  },

  renderHTML({ node, HTMLAttributes }) {
    const noteId = String(node.attrs.noteId);
    return [
      "a",
      mergeAttributes(HTMLAttributes, {
        "data-note-id": noteId,
        href: notePath(noteId),
      }),
      String(node.attrs.name),
    ];
  },

  renderText({ node }) {
    return String(node.attrs.name);
  },

  // Without this, a note holding only a link counts as empty and is not saved.
  extendNodeSchema(extension) {
    return extension.name === NOTE_LINK
      ? { leafText: (node: DocumentNode) => String(node.attrs.name) }
      : {};
  },

  addNodeView() {
    return ReactNodeViewRenderer(NoteLinkView, { as: "span" });
  },

  /** A link in text being edited cannot take the focus, so it has a key. */
  addKeyboardShortcuts() {
    return {
      "Alt-Enter": ({ editor }) => {
        const link = linkAtCursor(editor);
        if (link) {
          openNote(String(link.attrs.noteId));
        }
        return link !== undefined;
      },
    };
  },
});
