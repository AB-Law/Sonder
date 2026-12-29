/** The state of the @ picker: what is typed, what fits, and the row chosen. */
import type { Editor } from "@tiptap/core";
import { useEditorState } from "@tiptap/react";
import { useState, type RefObject } from "react";

import { createTarget } from "./linkApi";
import { choicesFor, type Choice } from "./linkChoices";
import { learnNames } from "./linkNames";
import { linkQuery, type LinkQuery } from "./linkQuery";
import { NOTE_LINK } from "./noteLink";
import { usePickerKeys, type PickerKeys } from "./usePickerKeys";
import { useTargets } from "./useTargets";

/** Puts the link where the @ and its words are, if they are still there. */
function insert(editor: Editor, from: number, noteId: string, name: string) {
  const query = linkQuery(editor.state);
  if (query?.from !== from) {
    return;
  }
  learnNames([[noteId, name]]);
  editor
    .chain()
    .focus()
    .insertContentAt({ from, to: query.to }, [
      { type: NOTE_LINK, attrs: { noteId, name } },
      { type: "text", text: " " },
    ])
    .run();
}

function useCreate(editor: Editor) {
  const [state, setState] = useState<"idle" | "creating" | "failed">("idle");
  const create = async (from: number, name: string, spaceId: string | null) => {
    setState("creating");
    const noteId = await createTarget(name, spaceId);
    setState(noteId ? "idle" : "failed");
    if (noteId) {
      insert(editor, from, noteId, name);
    }
  };
  return { state, create };
}

/** Escape closes this @ only. Once it is gone, the next one opens. */
function useDismiss(query: LinkQuery | null) {
  const [closed, setClosed] = useState<number | null>(null);
  if (closed !== null && query === null) {
    setClosed(null);
  }
  const close = () => {
    setClosed(query?.from ?? null);
  };
  return { open: query !== null && query.from !== closed, close };
}

export function useLinkPicker(
  editor: Editor,
  noteId: string,
  keys: RefObject<PickerKeys | null>,
) {
  const query = useEditorState({
    editor,
    selector: ({ editor: now }) => linkQuery(now.state),
  });
  const { open, close } = useDismiss(query);
  const [chosen, setChosen] = useState({ words: "", index: 0 });
  const words = query?.words ?? "";
  const { targets, retry } = useTargets(open ? words : null, noteId);
  const making = useCreate(editor);
  const choices = open ? choicesFor(targets, words) : [];
  const index =
    chosen.words === words ? Math.min(chosen.index, choices.length - 1) : 0;

  const choose = (choice: Choice | undefined) => {
    if (!query || !choice) {
      return;
    }
    if (choice.kind === "retry") {
      retry();
    } else if (choice.kind === "create") {
      void making.create(query.from, choice.name, choice.spaceId);
    } else {
      insert(editor, query.from, choice.target.noteId, choice.target.name);
    }
  };

  usePickerKeys(keys, {
    open,
    move: (step) => {
      const count = Math.max(choices.length, 1);
      setChosen({ words, index: (index + step + count) % count });
    },
    pick: () => {
      choose(choices[index]);
    },
    close,
    empty: choices.length === 0,
  });

  return {
    query: open ? query : null,
    targets,
    choices,
    index,
    choose,
    creating: making.state,
  };
}
