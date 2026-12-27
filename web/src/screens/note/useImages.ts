import type { Editor } from "@tiptap/react";
import { useState } from "react";

import { addImages, type Adding, type Target } from "./addImages";

/** What is being added, and a way to add more. */
export function useImages({ noteId, saver }: Omit<Target, "report">) {
  const [adding, report] = useState<Adding>({ busy: false, problem: null });
  const add = (editor: Editor, files: File[]): boolean => {
    if (files.length === 0) {
      return false;
    }
    void addImages(editor, files, { noteId, saver, report });
    return true;
  };
  return { adding, add };
}
