/** Sends picked, pasted or dropped pictures, then puts each into the note. */
import type { Editor } from "@tiptap/react";

import { canKeep, uploadImage, type Upload } from "./imageApi";
import { IMAGE } from "./noteImage";
import type { NoteSaver } from "./noteSaver";

export interface Adding {
  busy: boolean;
  /** Why the last picture was not added. */
  problem: Exclude<Upload, "added"> | null;
}

export interface Target {
  noteId: string;
  saver: NoteSaver;
  report: (adding: Adding) => void;
}

async function send(
  editor: Editor,
  file: File,
  { noteId, saver }: Target,
): Promise<Upload> {
  if (!canKeep(file)) {
    return "not-a-picture";
  }
  // A picture belongs to a note, so a new note is stored first.
  if (!(await saver.storeNow(editor.state.doc))) {
    return "failed";
  }
  const imageId = crypto.randomUUID();
  const sent = await uploadImage(noteId, imageId, file);
  if (sent === "added" && !editor.isDestroyed) {
    insert(editor, imageId);
  }
  return sent;
}

/** After the chosen text, and never in the middle of the title. */
function insert(editor: Editor, imageId: string): void {
  const { doc, selection } = editor.state;
  const title = doc.firstChild?.nodeSize ?? 0;
  const at = selection.to < title ? title : selection.to;
  editor.chain().insertContentAt(at, { type: IMAGE, attrs: { imageId } }).run();
}

export async function addImages(
  editor: Editor,
  files: File[],
  target: Target,
): Promise<void> {
  target.report({ busy: true, problem: null });
  let problem: Adding["problem"] = null;
  for (const file of files) {
    const sent = await send(editor, file, target);
    if (sent !== "added") {
      problem = sent;
    }
  }
  target.report({ busy: false, problem });
}
