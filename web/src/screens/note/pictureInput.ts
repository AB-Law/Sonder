/** Which pasted and dropped things are pictures, and adding them. */
import type { EditorProps } from "@tiptap/pm/view";

/**
 * Text copied from a document can carry a drawing of itself as a file. That is
 * text, so it is left to the editor.
 */
export function pastedFiles(data: DataTransfer | null): File[] {
  if (data === null) {
    return [];
  }
  const richText =
    data.getData("text/plain") !== "" && data.getData("text/html") !== "";
  return richText ? [] : Array.from(data.files);
}

export function pictureHandlers(
  /** Says whether there was anything to add. */
  addFiles: (files: File[]) => boolean,
  moveTo: (position: number) => void,
): Pick<EditorProps, "handlePaste" | "handleDrop"> {
  return {
    handlePaste: (_view, event) => addFiles(pastedFiles(event.clipboardData)),
    handleDrop: (view, event) => {
      const files = Array.from(event.dataTransfer?.files ?? []);
      if (files.length === 0) {
        return false;
      }
      const at = view.posAtCoords({ left: event.clientX, top: event.clientY });
      if (at !== null) {
        moveTo(at.pos);
      }
      // Handled here, or the browser would leave the note to open the file.
      event.preventDefault();
      return addFiles(files);
    },
  };
}
