import type { SaveState, SaveStatus } from "./noteSaver";

const LABELS: Record<SaveStatus, string> = {
  untouched: "",
  saving: "Saving…",
  saved: "Saved",
  offline: "Not saved",
  "signed-out": "Not saved",
  refused: "Not saved",
};

/** What to say when a save did not go through, and the text is kept here. */
const KEPT: Partial<Record<SaveStatus, string>> = {
  offline:
    "Sonder is offline. Keep writing: this is sent when the connection is back.",
  "signed-out":
    "You are signed out. Sign in again in another tab, and this is sent.",
  refused: "Sonder could not save this text. Copy it before you leave.",
};

/** The same, when the browser would not keep it either. */
const ONLY_HERE: Partial<Record<SaveStatus, string>> = {
  offline:
    "Sonder is offline, and this browser could not keep your text. Keep this page open.",
  "signed-out":
    "You are signed out. Sign in again in another tab, and keep this page open.",
  refused: KEPT.refused ?? "",
};

function label({ status, kept }: SaveState): string {
  const waiting = status === "offline" || status === "signed-out";
  return waiting && kept ? "Saved on this device" : LABELS[status];
}

export function SaveLabel({ state }: { state: SaveState }) {
  return (
    <span role="status" className="note-status">
      {label(state)}
    </span>
  );
}

export function SaveBanners({ state }: { state: SaveState }) {
  const problem = (state.kept ? KEPT : ONLY_HERE)[state.status];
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
