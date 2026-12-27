import {
  useEditorState,
  type ChainedCommands,
  type Editor,
} from "@tiptap/react";
import type { Ref } from "react";

type Style = "text" | "title" | "heading" | "subheading" | "quote";

const STYLES: Record<Style, string> = {
  text: "Text",
  title: "Title",
  heading: "Heading",
  subheading: "Subheading",
  quote: "Quote",
};

const LEVELS = { title: 1, heading: 2, subheading: 3 } as const;

function styleAt(editor: Editor): Style {
  const headings = ["title", "heading", "subheading"] as const;
  const heading = headings.find((name) =>
    editor.isActive("heading", { level: LEVELS[name] }),
  );
  return heading ?? (editor.isActive("blockquote") ? "quote" : "text");
}

function isStyle(value: string): value is Style {
  return value in STYLES;
}

function setStyle(editor: Editor, style: Style): void {
  const chain: ChainedCommands = editor.chain().focus();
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

interface Props {
  editor: Editor;
  ref: Ref<HTMLDivElement>;
}

export function Toolbar({ editor, ref }: Props) {
  const active = useEditorState({
    editor,
    selector: () => ({
      style: styleAt(editor),
      bullets: editor.isActive("bulletList"),
      numbers: editor.isActive("orderedList"),
    }),
  });

  return (
    <div ref={ref} role="toolbar" aria-label="Formatting" className="note-bar">
      <select
        aria-label="Paragraph style"
        className="note-tool"
        value={active.style}
        onChange={(event) => {
          const { value } = event.target;
          if (isStyle(value)) {
            setStyle(editor, value);
          }
        }}
      >
        {Object.entries(STYLES).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>
      <button
        type="button"
        className="note-tool"
        aria-pressed={active.bullets}
        onClick={() => editor.chain().focus().toggleBulletList().run()}
      >
        Bulleted list
      </button>
      <button
        type="button"
        className="note-tool"
        aria-pressed={active.numbers}
        onClick={() => editor.chain().focus().toggleOrderedList().run()}
      >
        Numbered list
      </button>
    </div>
  );
}
