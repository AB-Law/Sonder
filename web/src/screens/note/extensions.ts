/** What a note may hold: styled text, links, lists, tables, dividers and pictures. */
import { getSchema } from "@tiptap/core";
import Highlight from "@tiptap/extension-highlight";
import TextAlign from "@tiptap/extension-text-align";
import UniqueID from "@tiptap/extension-unique-id";
import { Placeholder } from "@tiptap/extensions";
import StarterKit from "@tiptap/starter-kit";

import { BLOCKS } from "./blocks";
import { NoteImage } from "./noteImage";
import { NoteLink } from "./noteLink";
import { IDENTIFIED, newId, PastedIds } from "./pastedIds";
import type { Content } from "./noteApi";
import { TEXT_MARKS } from "./textMarks";
import { WebLink } from "./webLink";

export const EXTENSIONS = [
  StarterKit.configure({
    heading: { levels: [1, 2, 3] },
    code: false,
    codeBlock: false,
    link: false,
  }),
  Highlight,
  TextAlign.configure({
    types: ["paragraph", "heading"],
    alignments: ["left", "center"],
  }),
  ...TEXT_MARKS,
  ...BLOCKS,
  NoteImage,
  NoteLink,
  WebLink,
  // The backend finds each paragraph by this ID, in `attrs.id`.
  UniqueID.configure({ types: IDENTIFIED, generateID: newId }),
  PastedIds,
  Placeholder.configure({
    showOnlyCurrent: false,
    placeholder: ({ node, pos, editor }) => {
      if (pos === 0 && node.type.name === "heading") {
        return "Untitled";
      }
      // Only under an empty title, so it does not repeat on every new line.
      const first = editor.state.doc.firstChild?.nodeSize ?? 0;
      const blank = editor.state.doc.childCount <= 2 && pos === first;
      return blank && node.type.name === "paragraph"
        ? "Start anywhere. You can sort it out later."
        : "";
    },
  }),
];

/** A title and one empty line. */
export const NEW_NOTE: Content = {
  type: "doc",
  content: [{ type: "heading", attrs: { level: 1 } }, { type: "paragraph" }],
};

/**
 * Whether the editor can show all of a stored note. It would drop what it does
 * not know, and the next save would be without it.
 */
export function canShow(content: Content): boolean {
  try {
    getSchema(EXTENSIONS).nodeFromJSON(content).check();
    return true;
  } catch {
    return false;
  }
}
