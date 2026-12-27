/** Goes to the paragraph the address points at, such as a search result. */
import type { Editor } from "@tiptap/react";
import { Plugin, PluginKey } from "@tiptap/pm/state";
import { Decoration, DecorationSet } from "@tiptap/pm/view";
import { useEffect } from "react";

import { askedParagraph } from "../../shared/noteAddress";

interface Found {
  from: number;
  to: number;
}

function find(editor: Editor, paragraph: string): Found | null {
  let found: Found | null = null;
  editor.state.doc.descendants((node, position) => {
    if (node.attrs.id === paragraph) {
      found = { from: position, to: position + node.nodeSize };
    }
    return found === null;
  });
  return found;
}

/** Marks the paragraph until the note is next changed. */
function marker(key: PluginKey, { from, to }: Found): Plugin<DecorationSet> {
  return new Plugin<DecorationSet>({
    key,
    state: {
      init: (_config, state) =>
        DecorationSet.create(state.doc, [
          Decoration.node(from, to, { class: "note-found" }),
        ]),
      apply: (change, marks) =>
        change.docChanged ? DecorationSet.empty : marks,
    },
    props: {
      decorations(state) {
        return this.getState(state);
      },
    },
  });
}

export function useFoundParagraph(editor: Editor): void {
  useEffect(() => {
    const paragraph = askedParagraph();
    const found = paragraph === null ? null : find(editor, paragraph);
    if (found === null) {
      return;
    }
    const key = new PluginKey("found");
    editor.registerPlugin(marker(key, found));
    // The editor is put on the page after this runs.
    const frame = requestAnimationFrame(() => {
      editor.commands.focus(found.from + 1, { scrollIntoView: false });
      const element = editor.view.nodeDOM(found.from);
      if (element instanceof HTMLElement) {
        element.scrollIntoView({ block: "center" });
      }
    });
    return () => {
      cancelAnimationFrame(frame);
      editor.unregisterPlugin(key);
    };
  }, [editor]);
}
