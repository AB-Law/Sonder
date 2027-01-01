/** A link to an imported note, by its name. */
import { notePath, openNote } from "../../../shared/noteAddress";

export function NoteName({
  noteId,
  name,
}: Readonly<{ noteId: string; name: string }>) {
  return (
    <a
      href={notePath(noteId)}
      className="font-semibold underline"
      onClick={(event) => {
        // A new tab or window is left to the browser.
        if (event.ctrlKey || event.metaKey || event.shiftKey) {
          return;
        }
        event.preventDefault();
        openNote(noteId);
      }}
    >
      {name}
    </a>
  );
}
