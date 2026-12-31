/**
 * A web address in the text. Only http and https become links, and Sonder never
 * fetches the page: the browser opens it in a new tab.
 */
import type { Editor } from "@tiptap/core";
import Link from "@tiptap/extension-link";
import { Plugin } from "@tiptap/pm/state";

import "./links.css";

const WEB_ADDRESS = /^https?:\/\/[^\s]+$/i;

export function isWebAddress(address: string): boolean {
  return WEB_ADDRESS.test(address);
}

/** The new tab cannot reach back into this one, nor learn where it came from. */
function openTab(address: string): boolean {
  if (!isWebAddress(address)) {
    return false;
  }
  window.open(address, "_blank", "noopener,noreferrer");
  return true;
}

/** The address of the text just before or after the cursor. */
function addressAtCursor(editor: Editor): string {
  const { $from } = editor.state.selection;
  const mark = [$from.nodeAfter, $from.nodeBefore]
    .flatMap((node) => node?.marks ?? [])
    .find((found) => found.type.name === "link");
  return mark ? String(mark.attrs.href) : "";
}

export const WebLink = Link.extend({
  // Words typed after a link are not part of it.
  inclusive: () => false,

  // Only the address is stored. A pasted page cannot say how its links open.
  addAttributes() {
    return { href: { default: null } };
  },

  addProseMirrorPlugins() {
    // The library opens a tab that can reach this one, so clicks are ours.
    const open = new Plugin({
      props: {
        handleClick: (view, _position, event) => {
          const { target } = event;
          if (!view.editable || event.button !== 0) {
            return false;
          }
          const link = target instanceof Element && target.closest("a");
          return link ? openTab(link.getAttribute("href") ?? "") : false;
        },
      },
    });
    return [...(this.parent?.() ?? []), open];
  },

  /** A link in text being edited cannot take the focus, so it has a key. */
  addKeyboardShortcuts() {
    return {
      "Alt-Enter": ({ editor }) => openTab(addressAtCursor(editor)),
    };
  },
}).configure({
  openOnClick: false,
  isAllowedUri: isWebAddress,
  // Words such as "notes.md" look like addresses too, so the scheme is needed.
  shouldAutoLink: isWebAddress,
});
