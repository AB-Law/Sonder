import { Editor } from "@tiptap/core";
import { afterEach, describe, expect, it, vi } from "vitest";

import { EXTENSIONS } from "./extensions";

let editor: Editor | undefined;

afterEach(() => {
  vi.unstubAllGlobals();
  editor?.destroy();
});

/** Pastes plain lines into an empty note, and counts the changes made. */
function paste(lines: string[]) {
  // jsdom has no clipboard events, and the editor makes one to paste.
  vi.stubGlobal("ClipboardEvent", Event);
  editor = new Editor({ extensions: EXTENSIONS });
  let steps = 0;
  editor.on("transaction", ({ transaction, appendedTransactions }) => {
    for (const one of [transaction, ...appendedTransactions]) {
      steps += one.steps.length;
    }
  });
  editor.view.pasteText(lines.join("\n"));
  const ids: unknown[] = [];
  editor.state.doc.descendants((node) => {
    if (node.type.name === "paragraph") {
      ids.push(node.attrs.id);
    }
  });
  return { ids, steps };
}

describe("pasted paragraphs", () => {
  it("each have an ID of their own", () => {
    const { ids } = paste(["one", "two", "three"]);
    expect(ids).toHaveLength(3);
    expect(new Set(ids).size).toBe(3);
    expect(ids).not.toContain(null);
  });

  it("need no further change for each of them", () => {
    const { steps } = paste(Array.from({ length: 200 }, (_, i) => String(i)));
    expect(steps).toBeLessThan(5);
  });
});
