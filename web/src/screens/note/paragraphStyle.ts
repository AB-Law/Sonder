/** The paragraph styles, as the toolbar names them. */
import type { ChainedCommands, Editor } from "@tiptap/react";

export type Style = "text" | "title" | "heading" | "subheading" | "quote";

export const STYLES: Record<Style, string> = {
  text: "Text",
  title: "Title",
  heading: "Heading",
  subheading: "Subheading",
  quote: "Quote",
};

const LEVELS = { title: 1, heading: 2, subheading: 3 } as const;

export function styleAt(editor: Editor): Style {
  const headings = ["title", "heading", "subheading"] as const;
  const heading = headings.find((name) =>
    editor.isActive("heading", { level: LEVELS[name] }),
  );
  return heading ?? (editor.isActive("blockquote") ? "quote" : "text");
}

export function isStyle(value: string): value is Style {
  return value in STYLES;
}

export function setStyle(editor: Editor, style: Style): void {
  const chain: ChainedCommands = editor.chain();
  if (style === "quote") {
    chain.setParagraph().setBlockquote().run();
    return;
  }
  if (editor.isActive("blockquote")) {
    chain.unsetBlockquote();
  }
  if (style === "text") {
    chain.setParagraph().run();
  } else {
    chain.setHeading({ level: LEVELS[style] }).run();
  }
}
