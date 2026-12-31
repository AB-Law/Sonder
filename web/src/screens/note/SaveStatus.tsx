import { openConflict } from "../../shared/conflictAddress";
import type { SaveState, SaveStatus } from "./noteSaver";
import { useConflict } from "./useConflict";

const LABELS: Record<SaveStatus, string> = {
  untouched: "",
  saving: "Saving…",
  saved: "Saved",
  offline: "Not saved",
  full: "Not saved",
  "signed-out": "Not saved",
  refused: "Not saved",
};

/** What to say when a save did not go through, and the text is kept here. */
const KEPT: Partial<Record<SaveStatus, string>> = {
  offline:
    "Sonder is offline. Keep writing: this is sent when the connection is back.",
  full: "Your account is full. Delete something to make room, and this is sent.",
  "signed-out":
    "You are signed out. Sign in again in another tab, and this is sent.",
  refused: "Sonder could not save this text. Copy it before you leave.",
};

/** The same, when the browser would not keep it either. */
const ONLY_HERE: Partial<Record<SaveStatus, string>> = {
  offline:
    "Sonder is offline, and this browser could not keep your text. Keep this page open.",
  full: "Your account is full, and this browser could not keep your text. Keep this page open.",
  "signed-out":
    "You are signed out. Sign in again in another tab, and keep this page open.",
  refused: KEPT.refused ?? "",
};

function label({ status, kept }: SaveState): string {
  const waiting =
    status === "offline" || status === "full" || status === "signed-out";
  return waiting && kept ? "Saved on this device" : LABELS[status];
}

export function SaveLabel({ state }: { state: SaveState }) {
  return (
    <span role="status" className="note-status">
      {label(state)}
    </span>
  );
}

/** Another text of this note: waiting for a choice, or only known to exist. */
function ConflictBanner({ noteId, told }: { noteId: string; told: boolean }) {
  const conflict = useConflict(noteId, told);
  if (conflict === "waiting") {
    return (
      <div role="alert" className="note-banner">
        <p>
          This note was changed on two devices. Both versions are safe.{" "}
          <button
            type="button"
            className="note-banner-action"
            onClick={() => {
              openConflict(noteId);
            }}
          >
            Choose which to keep
          </button>
        </p>
      </div>
    );
  }
  return conflict === "unknown" && told ? (
    <p role="alert" className="note-banner">
      This note was also changed somewhere else. What you see is saved as the
      newest, and the other text is kept in its history.
    </p>
  ) : null;
}

interface BannersProps {
  /** Null for a note that is not stored yet, which has nothing to ask about. */
  noteId: string | null;
  state: SaveState;
}

export function SaveBanners(props: BannersProps) {
  const { noteId, state } = props;
  const problem = (state.kept ? KEPT : ONLY_HERE)[state.status];
  return (
    <>
      {problem && (
        <p role="alert" className="note-banner">
          {problem}
        </p>
      )}
      {noteId && <ConflictBanner noteId={noteId} told={state.conflict} />}
    </>
  );
}
