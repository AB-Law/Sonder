/**
 * Font and size for chosen words. A note stores a name from these lists, never
 * CSS, so pasted pages cannot bring their own fonts and both themes keep working.
 * Plain text has no mark.
 */
import { Mark } from "@tiptap/core";

export interface TextChoice {
  /** The mark's name in a stored note. */
  mark: "textFont" | "textSize";
  label: string;
  /** What plain text looks like, then what can be chosen instead. */
  plain: string;
  others: Record<string, string>;
}

export const FONT: TextChoice = {
  mark: "textFont",
  label: "Font",
  plain: "Newsreader",
  others: { inter: "Inter", mono: "Monospace" },
};

export const SIZE: TextChoice = {
  mark: "textSize",
  label: "Text size",
  plain: "Normal",
  others: { small: "Small", large: "Large" },
};

function choiceMark({ mark, others }: TextChoice, attribute: string) {
  const known = (value: string | null) => value !== null && value in others;
  return Mark.create({
    name: mark,
    addAttributes() {
      return {
        value: {
          default: null,
          parseHTML: (element: HTMLElement) => element.getAttribute(attribute),
          renderHTML: ({ value }: Record<string, unknown>) => ({
            [attribute]: value,
          }),
        },
      };
    },
    parseHTML() {
      return [
        {
          tag: `span[${attribute}]`,
          getAttrs: (element) =>
            known(element.getAttribute(attribute)) ? null : false,
        },
      ];
    },
    renderHTML({ HTMLAttributes }) {
      return ["span", HTMLAttributes, 0];
    },
  });
}

export const TEXT_MARKS = [
  choiceMark(FONT, "data-font"),
  choiceMark(SIZE, "data-size"),
];
