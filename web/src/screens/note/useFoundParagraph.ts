/** Goes to a paragraph: the one in the address, or one asked for on screen. */
import type { Editor } from "@tiptap/react";
import { Plugin, PluginKey } from "@tiptap/pm/state";
import { Decoration, DecorationSet } from "@tiptap/pm/view";
import { useEffect } from "react";

import { askedParagraph, onAddressChange } from "../../shared/noteAddress";
import { SHOW_PARAGRAPH } from "./showParagraph";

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

/** Marks and scrolls to a paragraph. Answers how to take the mark away. */
function goToParagraph(editor: Editor, paragraph: string | null) {
  const found = paragraph === null ? null : find(editor, paragraph);
  if (found === null) {
    return undefined;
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
}

export function useFoundParagraph(editor: Editor): void {
  useEffect(() => {
    let clear = goToParagraph(editor, askedParagraph());
    function show(paragraph: string) {
      clear?.();
      clear = goToParagraph(editor, paragraph);
    }
    function asked(event: Event) {
      if (event instanceof CustomEvent && typeof event.detail === "string") {
        show(event.detail);
      }
    }
    window.addEventListener(SHOW_PARAGRAPH, asked);
    // The note on screen can be opened again at another paragraph.
    const stop = onAddressChange(() => {
      const paragraph = askedParagraph();
      if (paragraph !== null) {
        show(paragraph);
      }
    });
    return () => {
      stop();
      window.removeEventListener(SHOW_PARAGRAPH, asked);
      clear?.();
    };
  }, [editor]);
}
