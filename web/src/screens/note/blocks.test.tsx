import { getSchema } from "@tiptap/core";
import { Editor } from "@tiptap/react";
import { afterEach, expect, test } from "vitest";

import { EXTENSIONS } from "./extensions";

let editor: Editor;

afterEach(() => {
  editor.destroy();
});

/** An editor holding one paragraph, with the cursor in it. */
function open(): Editor {
  const id = "22222222-2222-4222-8222-222222222222";
  const content = [{ type: "text", text: "Covered." }];
  editor = new Editor({
    element: document.createElement("div"),
    extensions: EXTENSIONS,
    content: {
      type: "doc",
      content: [{ type: "paragraph", attrs: { id }, content }],
    },
  });
  editor.commands.focus("end");
  return editor;
}

/** The ID of every paragraph, wherever it sits. The backend needs them all. */
function ids(): unknown[] {
  const found: unknown[] = [];
  editor.state.doc.descendants((node) => {
    if (node.type.name === "paragraph") {
      found.push(node.attrs.id);
    }
  });
  return found;
}

function expectOwnIds(count: number): void {
  const found = ids();
  expect(found).toHaveLength(count);
  expect(found.every((id) => typeof id === "string" && id !== "")).toBe(true);
  expect(new Set(found).size).toBe(count);
}

function press(key: string, init: KeyboardEventInit = {}): void {
  editor.view.dom.dispatchEvent(new KeyboardEvent("keydown", { key, ...init }));
}

test("a check list keeps each paragraph's ID and can be ticked", () => {
  open().commands.toggleTaskList();
  editor.commands.splitListItem("taskItem");
  editor.commands.insertContent("Find the survey");

  press("Enter", { ctrlKey: true });

  // Two items and the empty line the editor keeps after a list.
  expectOwnIds(3);
  const ticks = editor.view.dom.querySelectorAll("input[type=checkbox]");
  expect([...ticks].map((box) => box.matches(":checked"))).toEqual([
    false,
    true,
  ]);
  expect(ticks[1]?.getAttribute("aria-label")).toBe("Done: Find the survey");
  expect(getSchema(EXTENSIONS).nodeFromJSON(editor.getJSON())).toBeTruthy();
});

test("a nested check item has its own ID", () => {
  open().commands.toggleTaskList();
  editor.commands.splitListItem("taskItem");

  expect(editor.commands.sinkListItem("taskItem")).toBe(true);

  // Two items and the empty line the editor keeps after a list.
  expectOwnIds(3);
});

test("every cell of a table has its own ID, also after it grows", () => {
  open().commands.insertTable({ rows: 2, cols: 2, withHeaderRow: true });
  // The first line, four cells and the empty line after the table.
  expectOwnIds(6);

  editor.commands.addRowAfter();
  editor.commands.addColumnAfter();

  expectOwnIds(11);
});

test("Ctrl Enter outside a check list still breaks the line", () => {
  open();

  press("Enter", { ctrlKey: true });

  expect(editor.view.dom.querySelector("br")).not.toBeNull();
});
