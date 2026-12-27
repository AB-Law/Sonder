import type { Editor } from "@tiptap/react";
import { useRef } from "react";

interface Props {
  editor: Editor;
  label: string;
  value: string;
  options: Record<string, string>;
  onPick: (value: string) => void;
}

/**
 * A list in the toolbar. Arrow keys change it one step at a time, so a choice
 * made by keyboard stays here. A choice made by pointer goes back to the text.
 */
export function ToolbarSelect({
  editor,
  label,
  value,
  options,
  onPick,
}: Props) {
  const byPointer = useRef(false);
  return (
    <select
      aria-label={label}
      className="note-tool"
      value={value}
      onPointerDown={() => {
        byPointer.current = true;
      }}
      onKeyDown={() => {
        byPointer.current = false;
      }}
      onChange={(event) => {
        onPick(event.target.value);
        if (byPointer.current) {
          editor.commands.focus();
        }
      }}
    >
      {Object.entries(options).map(([key, text]) => (
        <option key={key} value={key}>
          {text}
        </option>
      ))}
    </select>
  );
}
