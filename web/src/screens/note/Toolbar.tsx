import { useEditorState, type Editor } from "@tiptap/react";
import { Fragment, type ReactNode, type Ref } from "react";

import { isStyle, setStyle, styleAt, STYLES } from "./paragraphStyle";
import { FONT, SIZE, type TextChoice } from "./textMarks";
import { ToolbarSelect } from "./ToolbarSelect";
import { GROUPS, type Tool } from "./tools";

/** The empty value stands for plain text, which has no mark. */
function chosen(editor: Editor, { mark }: TextChoice): string {
  const value: unknown = editor.getAttributes(mark).value;
  return typeof value === "string" ? value : "";
}

function choose(editor: Editor, { mark }: TextChoice, value: string): void {
  const chain = editor.chain();
  if (value === "") {
    chain.unsetMark(mark).run();
  } else {
    chain.setMark(mark, { value }).run();
  }
}

function ToolButton({ editor, tool, on }: Omit<ButtonProps, "key">) {
  const { name, keys, face, run } = tool;
  return (
    <button
      type="button"
      className="note-tool note-button"
      aria-label={name}
      title={keys === undefined ? name : `${name} (${keys})`}
      aria-pressed={tool.isOn === undefined ? undefined : on}
      // Keeps the chosen words chosen, and the keyboard up on a phone.
      onMouseDown={(event) => {
        event.preventDefault();
      }}
      onClick={() => run(editor.chain().focus(), on).run()}
    >
      {face}
    </button>
  );
}

interface ButtonProps {
  editor: Editor;
  tool: Tool;
  on: boolean;
}

interface ListsProps {
  editor: Editor;
  font: string;
  size: string;
  style: string;
}

function Lists({ editor, font, size, style }: ListsProps) {
  const choices = [
    [FONT, font],
    [SIZE, size],
  ] as const;
  return (
    <>
      {choices.map(([choice, value]) => (
        <ToolbarSelect
          key={choice.mark}
          editor={editor}
          label={choice.label}
          value={value}
          options={{ "": choice.plain, ...choice.others }}
          onPick={(picked) => {
            choose(editor, choice, picked);
          }}
        />
      ))}
      <ToolbarSelect
        editor={editor}
        label="Paragraph style"
        value={style}
        options={STYLES}
        onPick={(picked) => {
          if (isStyle(picked)) {
            setStyle(editor, picked);
          }
        }}
      />
    </>
  );
}

interface ButtonsProps {
  editor: Editor;
  on: string[];
  hidden: string[];
}

/** A group with nothing to show leaves no divider behind. */
function Buttons({ editor, on, hidden }: ButtonsProps) {
  const groups = GROUPS.map((group) =>
    group.filter((tool) => !hidden.includes(tool.name)),
  ).filter((group) => group.length > 0);
  return groups.map((group) => (
    <Fragment key={group[0]?.name}>
      <span className="note-split" aria-hidden="true" />
      {group.map((tool) => (
        <ToolButton
          key={tool.name}
          editor={editor}
          tool={tool}
          on={on.includes(tool.name)}
        />
      ))}
    </Fragment>
  ));
}

interface Props {
  editor: Editor;
  ref: Ref<HTMLDivElement>;
  /** Buttons that need more than the editor, shown after the rest. */
  children?: ReactNode;
}

export function Toolbar({ editor, ref, children }: Props) {
  const active = useEditorState({
    editor,
    selector: () => ({
      font: chosen(editor, FONT),
      size: chosen(editor, SIZE),
      style: styleAt(editor),
      on: GROUPS.flat()
        .filter((tool) => tool.isOn?.(editor))
        .map((tool) => tool.name),
      hidden: GROUPS.flat()
        .filter((tool) => tool.isShown?.(editor) === false)
        .map((tool) => tool.name),
    }),
  });
  return (
    <div
      ref={ref}
      role="toolbar"
      aria-label="Formatting"
      className="note-bar"
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          editor.commands.focus();
        }
      }}
    >
      <Lists
        editor={editor}
        font={active.font}
        size={active.size}
        style={active.style}
      />
      <Buttons editor={editor} on={active.on} hidden={active.hidden} />
      {children}
    </div>
  );
}
