/** What a note may hold: headings, quotes and plain lists. */
import { getSchema } from "@tiptap/core";
import UniqueID from "@tiptap/extension-unique-id";
import { Placeholder } from "@tiptap/extensions";
import StarterKit from "@tiptap/starter-kit";

import type { Content } from "./noteApi";

export const EXTENSIONS = [
  StarterKit.configure({
    heading: { levels: [1, 2, 3] },
    bold: false,
    code: false,
    codeBlock: false,
    horizontalRule: false,
    italic: false,
    link: false,
    strike: false,
    underline: false,
  }),
  // The backend finds each paragraph by this ID, in `attrs.id`.
  UniqueID.configure({
    types: ["paragraph", "heading"],
    generateID: () => crypto.randomUUID(),
  }),
  Placeholder.configure({
    showOnlyCurrent: false,
    placeholder: ({ node, pos, editor }) => {
      if (pos === 0 && node.type.name === "heading") {
        return "Untitled";
      }
      // Only under an empty title, so it does not repeat on every new line.
      const first = editor.state.doc.firstChild?.nodeSize ?? 0;
      const blank = editor.state.doc.childCount <= 2 && pos === first;
      return blank ? "Start anywhere. You can sort it out later." : "";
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
