/**
 * Gives pasted paragraphs their IDs before they go in. Added afterwards they are
 * one change each, and a paste of thousands of paragraphs freezes for seconds.
 */
import { Extension } from "@tiptap/core";
import { Fragment, Slice, type Node } from "@tiptap/pm/model";
import { Plugin } from "@tiptap/pm/state";

/** The nodes that have an ID, in `attrs.id`. */
export const IDENTIFIED = ["paragraph", "heading"];

export function newId(): string {
  return crypto.randomUUID();
}

function identified(fragment: Fragment): Fragment {
  return Fragment.fromArray(fragment.content.map(withId));
}

function withId(node: Node): Node {
  if (node.isText) {
    return node;
  }
  const needed = IDENTIFIED.includes(node.type.name) && node.attrs.id === null;
  const attrs = needed ? { ...node.attrs, id: newId() } : node.attrs;
  return node.type.create(attrs, identified(node.content), node.marks);
}

export const PastedIds = Extension.create({
  name: "pastedIds",
  // After UniqueID, which takes the old IDs off what is pasted.
  priority: 1,
  addProseMirrorPlugins() {
    return [
      new Plugin({
        props: {
          transformPasted: ({ content, openStart, openEnd }) =>
            new Slice(identified(content), openStart, openEnd),
        },
      }),
    ];
  },
});
