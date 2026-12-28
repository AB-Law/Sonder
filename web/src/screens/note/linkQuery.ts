/** The words after an @ that the cursor is at the end of. */
import type { EditorState } from "@tiptap/pm/state";

export interface LinkQuery {
  /** Where the @ is, and where the words end. */
  from: number;
  to: number;
  words: string;
}

// An @ inside a word, as in an email address, asks for nothing.
const TYPED = /(?:^|\s)@([^@]{0,40})$/;

export function linkQuery(state: EditorState): LinkQuery | null {
  const { selection } = state;
  const { $from, empty } = selection;
  if (!empty || !$from.parent.isTextblock) {
    return null;
  }
  // A link already there stands as one unmatched character.
  const before = $from.parent.textBetween(0, $from.parentOffset, null, "￼");
  const words = TYPED.exec(before)?.[1];
  if (words === undefined || /^\s|￼/.test(words)) {
    return null;
  }
  const to = $from.pos;
  return { from: to - words.length - 1, to, words };
}
