/** Check lists and tables. */
import { TaskItem, TaskList } from "@tiptap/extension-list";
import { TableKit } from "@tiptap/extension-table";

/** Ticks and unticks by keyboard: the box itself is out of Tab's reach. */
const CheckItem = TaskItem.extend({
  // Ahead of the line break, which uses the same keys everywhere else.
  priority: 101,
  addKeyboardShortcuts() {
    return {
      ...this.parent?.(),
      "Mod-Enter": ({ editor }) => {
        if (!editor.isActive(this.name)) {
          return false;
        }
        const checked = editor.getAttributes(this.name).checked === true;
        return editor.commands.updateAttributes(this.name, {
          checked: !checked,
        });
      },
    };
  },
});

export const BLOCKS = [
  TaskList,
  CheckItem.configure({
    nested: true,
    a11y: {
      checkboxLabel: (node) => `Done: ${node.firstChild?.textContent ?? ""}`,
    },
  }),
  TableKit,
];
