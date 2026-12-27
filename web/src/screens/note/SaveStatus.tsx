import type { SaveState, SaveStatus } from "./noteSaver";

const LABELS: Record<SaveStatus, string> = {
  untouched: "",
  saving: "Saving…",
  saved: "Saved",
  offline: "Not saved",
  "signed-out": "Not saved",
  refused: "Not saved",
};

const PROBLEMS: Partial<Record<SaveStatus, string>> = {
  offline:
    "Sonder is not answering. Keep this page open: it is sent when the connection is back.",
  "signed-out":
    "You are signed out. Sign in again in another tab, and this note is saved.",
  refused: "Sonder could not save this text. Copy it before you leave.",
};

export function SaveLabel({ status }: { status: SaveStatus }) {
  return (
    <span role="status" className="note-status">
      {LABELS[status]}
    </span>
  );
}

export function SaveBanners({ state }: { state: SaveState }) {
  const problem = PROBLEMS[state.status];
  return (
    <>
      {problem && (
        <p role="alert" className="note-banner">
          {problem}
        </p>
      )}
      {state.conflict && (
        <p role="alert" className="note-banner">
          This note was also changed somewhere else. What you see is saved as
          the newest, and the other text is kept in its history.
        </p>
      )}
    </>
  );
}
