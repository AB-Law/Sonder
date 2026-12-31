/** Draft, canon or discarded, above the title, for spaces with labels on. */
import { isStatus, STATUS_ORDER, STATUSES } from "../../shared/noteStatus";
import { useNoteStatuses } from "./useNoteStatuses";
import "./noteStatus.css";

export function NoteStatusRow({ noteId }: { noteId: string }) {
  const { state, retry, failed, choose } = useNoteStatuses(noteId);

  if (state.kind === "loading") {
    return null;
  }
  if (state.kind === "failed") {
    return (
      <p className="note-column note-status" role="alert">
        The status did not load.{" "}
        <button type="button" className="note-tool" onClick={retry}>
          Try again
        </button>
      </p>
    );
  }
  const shown = state.value;
  if (shown.length === 0) {
    return null;
  }
  return (
    <div className="note-column note-status">
      {shown.map((each) => (
        <div key={each.space_id} className="note-status-row">
          <label>
            {shown.length > 1 ? `Status in ${each.space_name}` : "Status"}
            <select
              value={each.status}
              onChange={(event) => {
                const { value } = event.target;
                if (isStatus(value)) {
                  void choose(shown, each.space_id, value);
                }
              }}
            >
              {STATUS_ORDER.map((status) => (
                <option key={status} value={status}>
                  {STATUSES[status].word}
                </option>
              ))}
            </select>
          </label>
          <p role="status">{STATUSES[each.status].meaning}</p>
        </div>
      ))}
      {failed && (
        <p role="alert" className="note-status-failed">
          That was not saved. Try again.
        </p>
      )}
    </div>
  );
}
