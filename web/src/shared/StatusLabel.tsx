import { STATUSES, type NoteStatus } from "./noteStatus";
import "./statusLabel.css";

/** Its own word and mark, not only a colour. */
export function StatusLabel({ status }: { status: NoteStatus }) {
  return (
    <span className="status-label" data-status={status}>
      {STATUSES[status].word}
    </span>
  );
}
