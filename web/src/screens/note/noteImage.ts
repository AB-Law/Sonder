/**
 * A picture in a note. The note keeps only the image's ID and description, so it
 * never loads anything from another website.
 */
import { mergeAttributes, Node } from "@tiptap/core";
import { NodeSelection } from "@tiptap/pm/state";
import { ReactNodeViewRenderer } from "@tiptap/react";

import { imageSource, isImageId } from "./imageApi";
import { ImageView } from "./ImageView";

export const IMAGE = "noteImage";

export const NoteImage = Node.create({
  name: IMAGE,
  group: "block",
  atom: true,
  draggable: true,

  addAttributes() {
    return {
      imageId: { default: "", rendered: false },
      alt: { default: "", rendered: false },
    };
  },

  parseHTML() {
    return [
      {
        tag: "img[data-image-id]",
        getAttrs: (element) => {
          const imageId = element.getAttribute("data-image-id") ?? "";
          const alt = element.getAttribute("alt") ?? "";
          return isImageId(imageId) ? { imageId, alt } : false;
        },
      },
    ];
  },

  renderHTML({ node, HTMLAttributes }) {
    const imageId = String(node.attrs.imageId);
    return [
      "img",
      mergeAttributes(HTMLAttributes, {
        "data-image-id": imageId,
        src: imageSource(imageId),
        alt: String(node.attrs.alt),
      }),
    ];
  },

  addNodeView() {
    return ReactNodeViewRenderer(ImageView);
  },

  /** Enter on a chosen picture goes to its description. */
  addKeyboardShortcuts() {
    return {
      Enter: ({ editor }) => {
        const { selection } = editor.state;
        if (
          !(selection instanceof NodeSelection) ||
          selection.node.type.name !== this.name
        ) {
          return false;
        }
        const view = editor.view.nodeDOM(selection.from);
        if (view instanceof HTMLElement) {
          view.querySelector("input")?.focus();
        }
        return true;
      },
    };
  },
});
