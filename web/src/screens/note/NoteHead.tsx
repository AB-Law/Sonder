/** The bar above a note: the way home, "Saved", the views and Details. */
import { openHome } from "../../shared/noteAddress";
import type { View } from "../../shared/viewAddress";
import { NoteDetails } from "./NoteDetails";
import type { SaveStatus } from "./noteSaver";
import { SaveLabel } from "./SaveStatus";
import { useDetailsOpen } from "./useDetailsPanel";
import { ViewSwitch } from "./ViewSwitch";

interface Props {
  noteId: string;
  status: SaveStatus;
  stored: boolean;
  view: View;
  narrow: boolean;
  onView: (view: View) => void;
}

export function NoteHead(props: Props) {
  const { noteId, status, stored, view, narrow, onView } = props;
  const [details, setDetails] = useDetailsOpen(view === "split");
  return (
    <header className="note-head">
      <button type="button" className="note-tool" onClick={openHome}>
        ← Home
      </button>
      <SaveLabel status={status} />
      <ViewSwitch
        view={view}
        narrow={narrow}
        onChange={(next) => {
          // Two halves need the width. Details can be opened again.
          if (next === "split") {
            setDetails(false);
          }
          onView(next);
        }}
      />
      <NoteDetails
        noteId={noteId}
        stored={stored}
        open={details}
        onOpen={setDetails}
      />
    </header>
  );
}
