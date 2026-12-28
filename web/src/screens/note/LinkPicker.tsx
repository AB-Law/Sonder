/** The list under the @: arrows choose, Enter links, Escape closes. */
import type { Editor } from "@tiptap/core";
import { useLayoutEffect, useState, type RefObject } from "react";

import type { Choice } from "./linkChoices";
import { useLinkPicker } from "./useLinkPicker";
import type { PickerKeys } from "./usePickerKeys";
import "./links.css";

const LIST = "note-link-choices";
/** Enough for five rows. */
const ROOM = 240;
const TALLEST = 376;

interface Props {
  editor: Editor;
  noteId: string;
  keys: RefObject<PickerKeys | null>;
}

/** Below the @, or above it near the foot of the window, and never off it. */
function placeAt(editor: Editor, from: number) {
  // Not laid out, as in tests: the style sheet's corner will do.
  try {
    const at = editor.view.coordsAtPos(from);
    const left = Math.min(at.left, Math.max(window.innerWidth - 396, 8));
    const below = window.innerHeight - at.bottom;
    return below >= ROOM || below >= at.top
      ? { left, top: at.bottom + 6, maxHeight: Math.min(below - 14, TALLEST) }
      : {
          left,
          top: "auto",
          bottom: window.innerHeight - at.top + 6,
          maxHeight: Math.min(at.top - 14, TALLEST),
        };
  } catch {
    return {};
  }
}

/** Tells a screen reader which row is chosen while the focus stays in the text. */
function useChosenRow(editor: Editor, row: string | null): void {
  useLayoutEffect(() => {
    if (row === null) {
      return;
    }
    const text = editor.view.dom;
    // jsdom has no scrolling, hence the check.
    const chosen = document.getElementById(row);
    if (chosen && "scrollIntoView" in chosen) {
      chosen.scrollIntoView({ block: "nearest" });
    }
    text.setAttribute("aria-controls", LIST);
    text.setAttribute("aria-activedescendant", row);
    return () => {
      text.removeAttribute("aria-controls");
      text.removeAttribute("aria-activedescendant");
    };
  }, [editor, row]);
}

/** The list is fixed to the window, so it is placed again when that moves. */
function useFollowWindow(open: boolean): void {
  const [, setScrolls] = useState(0);
  useLayoutEffect(() => {
    if (!open) {
      return;
    }
    const moved = () => {
      setScrolls((count) => count + 1);
    };
    window.addEventListener("scroll", moved, true);
    window.addEventListener("resize", moved);
    return () => {
      window.removeEventListener("scroll", moved, true);
      window.removeEventListener("resize", moved);
    };
  }, [open]);
}

function Label({ choice }: { choice: Choice }) {
  if (choice.kind === "retry") {
    return <span>Try again</span>;
  }
  const [name, kind] =
    choice.kind === "note"
      ? [choice.target.name, choice.target.kind]
      : [choice.name, "Create a new note"];
  return (
    <>
      <span className="truncate">{name}</span>
      <small>{kind}</small>
    </>
  );
}

function said(picker: ReturnType<typeof useLinkPicker>): string {
  const { query, targets, choices, creating } = picker;
  if (creating !== "idle") {
    return creating === "creating"
      ? "Creating the note"
      : "The note was not created. Your words are still there.";
  }
  if (!query) {
    return "";
  }
  if (targets.kind !== "ready") {
    return targets.kind === "loading"
      ? "Looking for notes"
      : "Notes could not be read";
  }
  if (targets.notes.length === 0) {
    return "No note has that name";
  }
  return choices.length === 1
    ? "1 choice"
    : `${String(choices.length)} choices`;
}

export function LinkPicker({ editor, noteId, keys }: Props) {
  const picker = useLinkPicker(editor, noteId, keys);
  const { query, targets, choices, index, choose, creating } = picker;
  const row = choices.length > 0 ? `${LIST}-${String(index)}` : null;
  useFollowWindow(query !== null);
  const place = query ? placeAt(editor, query.from) : {};

  useChosenRow(editor, row);

  // Words that stay in view: what a sighted writer also needs to know.
  const shown =
    creating !== "idle" ||
    (query && (targets.kind !== "ready" || targets.notes.length === 0));

  return (
    <div className="link-picker" style={place} hidden={!query && !shown}>
      <p className={shown ? "link-note" : "sr-only"} aria-live="polite">
        {said(picker)}
      </p>
      <ul id={LIST} role="listbox" aria-label="Notes to link">
        {choices.map((choice, at) => (
          <li
            key={choice.kind === "note" ? choice.target.noteId : choice.kind}
            id={`${LIST}-${String(at)}`}
            role="option"
            aria-selected={at === index}
            // Keeps the cursor in the text, where the link goes.
            onMouseDown={(event) => {
              event.preventDefault();
            }}
            onClick={() => {
              choose(choice);
            }}
          >
            <Label choice={choice} />
          </li>
        ))}
      </ul>
    </div>
  );
}
