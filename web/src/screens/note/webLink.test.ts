import { Editor } from "@tiptap/react";
import { afterEach, expect, test, vi } from "vitest";

import { canShow, EXTENSIONS } from "./extensions";

let editor: Editor;

afterEach(() => {
  editor.destroy();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

function open(content = "<p></p>"): Editor {
  editor = new Editor({
    element: document.createElement("div"),
    extensions: EXTENSIONS,
    content,
  });
  editor.commands.focus("end");
  return editor;
}

/** The address of every link in the text. */
function addresses(): string[] {
  const found: string[] = [];
  editor.state.doc.descendants((node) => {
    for (const mark of node.marks) {
      if (mark.type.name === "link") {
        found.push(String(mark.attrs.href));
      }
    }
  });
  return found;
}

function paste(text: string): void {
  // The test browser has no clipboard events of its own.
  vi.stubGlobal("ClipboardEvent", Event);
  editor.view.pasteText(text);
}

const OTHER_KINDS = [
  "javascript:alert(1)",
  "data:text/html,hello",
  "file:///etc/passwd",
  "ftp://example.com/a",
  "mailto:sam@example.com",
  "www.example.com",
  "/notes/11111111-1111-4111-8111-111111111111",
];

test("a pasted web address becomes a link", () => {
  open();

  paste("See https://example.com/a_b?c=1 and HTTP://example.org today");

  expect(addresses()).toEqual([
    "https://example.com/a_b?c=1",
    "HTTP://example.org",
  ]);
});

test.each(OTHER_KINDS)("%s does not become a link", (address) => {
  open();

  paste(`See ${address} today`);
  editor.commands.setLink({ href: address });
  editor.commands.insertContent(`<a href="${address}">words</a>`);

  expect(addresses()).toEqual([]);
});

test("an address typed out becomes a link, without the words after it", () => {
  open();

  editor.commands.insertContent("https://example.com");
  editor.commands.insertContent(" ");
  editor.commands.insertContent("after");

  expect(addresses()).toEqual(["https://example.com"]);
  expect(editor.view.dom.querySelector("a")?.textContent).toBe(
    "https://example.com",
  );
});

test("only the address of a pasted link is stored", () => {
  open(
    '<p><a href="https://example.com" target="_self" rel="opener" title="x">a</a></p>',
  );

  const content = editor.getJSON();

  expect(JSON.stringify(content)).toContain(
    '"marks":[{"type":"link","attrs":{"href":"https://example.com"}}]',
  );
  expect(canShow({ ...content })).toBe(true);
});

test("Alt and Enter open the link beside the cursor in a tab of its own", () => {
  const opened = vi.spyOn(window, "open").mockReturnValue(null);
  open('<p><a href="https://example.com">there</a></p>');

  editor.view.dom.dispatchEvent(
    new KeyboardEvent("keydown", { key: "Enter", altKey: true }),
  );

  expect(opened).toHaveBeenCalledWith(
    "https://example.com",
    "_blank",
    "noopener,noreferrer",
  );
});
