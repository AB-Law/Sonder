import { openNote } from "../../../shared/noteAddress";
import { useDocumentTitle } from "../../../shared/useDocumentTitle";
import { NoteMap } from "./NoteMap";

export function MapScreen({ noteId }: { noteId: string }) {
  useDocumentTitle("Map · Sonder");
  return (
    <main className="map-screen">
      <h1 className="sr-only">Map of this note</h1>
      <header className="map-bar">
        <button
          type="button"
          className="map-tool"
          onClick={() => {
            openNote(noteId);
          }}
        >
          ← Note
        </button>
      </header>
      <NoteMap noteId={noteId} />
    </main>
  );
}
