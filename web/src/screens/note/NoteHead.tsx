/** The bar above a note: the way home, "Saved", the views and Details. */
import { openExplore } from "../../shared/exploreAddress";
import { openHistory } from "../../shared/historyAddress";
import { openHome } from "../../shared/noteAddress";
import type { View } from "../../shared/viewAddress";
import { NoteDetails } from "./NoteDetails";
import type { SaveState } from "./noteSaver";
import { SaveLabel } from "./SaveStatus";
import { useDetailsOpen } from "./useDetailsPanel";
import { ViewSwitch } from "./ViewSwitch";

interface Props {
  noteId: string;
  state: SaveState;
  stored: boolean;
  view: View;
  narrow: boolean;
  onView: (view: View) => void;
}

export function NoteHead(props: Props) {
  const { noteId, state, stored, view, narrow, onView } = props;
  const [details, setDetails] = useDetailsOpen(view === "split");
  return (
    <header className="note-head">
      <button type="button" className="note-tool" onClick={openHome}>
        ← Home
      </button>
      <SaveLabel state={state} />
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
      {stored && (
        <>
          <button
            type="button"
            className="note-tool"
            onClick={() => {
              openExplore(noteId);
            }}
          >
            Explore
          </button>
          <button
            type="button"
            className="note-tool"
            onClick={() => {
              openHistory(noteId);
            }}
          >
            History
          </button>
        </>
      )}
      <NoteDetails
        noteId={noteId}
        stored={stored}
        open={details}
        onOpen={setDetails}
      />
    </header>
  );
}
