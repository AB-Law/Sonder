/** The toolbar's buttons, in the groups the design shows. */
import type { ChainedCommands, Editor } from "@tiptap/react";
import type { ReactNode } from "react";

import { Icon } from "./icons";

export interface Tool {
  name: string;
  /** The keys that do the same from inside the text. */
  keys?: string;
  face: ReactNode;
  /** Missing for a button that only adds something. */
  isOn?: (editor: Editor) => boolean;
  /** Missing for a button that is always there. */
  isShown?: (editor: Editor) => boolean;
  run: (chain: ChainedCommands, on: boolean) => ChainedCommands;
}

const inCheckList = (editor: Editor) => editor.isActive("taskItem");
const inTable = (editor: Editor) => editor.isActive("table");

const WORDS: Tool[] = [
  {
    name: "Bold",
    keys: "Ctrl B",
    face: <b>B</b>,
    isOn: (editor) => editor.isActive("bold"),
    run: (chain) => chain.toggleBold(),
  },
  {
    name: "Italic",
    keys: "Ctrl I",
    face: <i>I</i>,
    isOn: (editor) => editor.isActive("italic"),
    run: (chain) => chain.toggleItalic(),
  },
  {
    name: "Underline",
    keys: "Ctrl U",
    face: <u>U</u>,
    isOn: (editor) => editor.isActive("underline"),
    run: (chain) => chain.toggleUnderline(),
  },
  {
    name: "Strikethrough",
    keys: "Ctrl Shift S",
    face: <s>S</s>,
    isOn: (editor) => editor.isActive("strike"),
    run: (chain) => chain.toggleStrike(),
  },
  {
    name: "Highlight",
    keys: "Ctrl Shift H",
    face: <mark>A</mark>,
    isOn: (editor) => editor.isActive("highlight"),
    run: (chain) => chain.toggleHighlight(),
  },
];

const LISTS: Tool[] = [
  {
    name: "Bulleted list",
    face: <Icon shape="bullets" />,
    isOn: (editor) => editor.isActive("bulletList"),
    run: (chain) => chain.toggleBulletList(),
  },
  {
    name: "Numbered list",
    face: <Icon shape="numbers" />,
    isOn: (editor) => editor.isActive("orderedList"),
    run: (chain) => chain.toggleOrderedList(),
  },
  {
    name: "Check list",
    face: <Icon shape="checks" />,
    isOn: (editor) => editor.isActive("taskList"),
    run: (chain) => chain.toggleTaskList(),
  },
  {
    name: "Tick item",
    keys: "Ctrl Enter",
    face: <Icon shape="tick" />,
    isOn: (editor) => editor.getAttributes("taskItem").checked === true,
    isShown: inCheckList,
    run: (chain, on) => chain.updateAttributes("taskItem", { checked: !on }),
  },
];

const LAYOUT: Tool[] = [
  {
    name: "Centre",
    keys: "Ctrl Shift E",
    face: <Icon shape="centre" />,
    isOn: (editor) => editor.isActive({ textAlign: "center" }),
    run: (chain, on) =>
      on ? chain.unsetTextAlign() : chain.setTextAlign("center"),
  },
  {
    name: "Divider",
    face: <Icon shape="divider" />,
    run: (chain) => chain.setHorizontalRule(),
  },
  {
    name: "Table",
    face: <Icon shape="table" />,
    // No table inside a table.
    isShown: (editor) => !inTable(editor),
    run: (chain) =>
      chain.insertTable({ rows: 2, cols: 2, withHeaderRow: true }),
  },
];

const TABLE: Tool[] = [
  {
    name: "Add row",
    face: "+ Row",
    isShown: inTable,
    run: (chain) => chain.addRowAfter(),
  },
  {
    name: "Add column",
    face: "+ Column",
    isShown: inTable,
    run: (chain) => chain.addColumnAfter(),
  },
  {
    name: "Remove row",
    face: "− Row",
    isShown: inTable,
    run: (chain) => chain.deleteRow(),
  },
  {
    name: "Remove column",
    face: "− Column",
    isShown: inTable,
    run: (chain) => chain.deleteColumn(),
  },
  {
    name: "Remove table",
    face: "− Table",
    isShown: inTable,
    run: (chain) => chain.deleteTable(),
  },
];

export const GROUPS = [WORDS, LISTS, LAYOUT, TABLE];
