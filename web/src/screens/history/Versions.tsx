/** The list beside the chosen version, once the history has been read. */
import { useCallback, useState } from "react";

import type { StoredText } from "../../shared/storedText";
import { useLoad } from "../../shared/useLoad";
import type { Content } from "../../shared/blocks";
import { readVersion, type History, type VersionSummary } from "./historyApi";
import { Preview } from "./Preview";
import { sittings } from "./sittings";
import { useOnline } from "../../shared/useOnline";
import { useRestore, type Outcome } from "./useRestore";
import { VersionList } from "./VersionList";
import { when } from "../../shared/when";

function noteOf(
  version: VersionSummary,
  history: History,
  restored: Outcome["restored"],
): string {
  if (version.id === history.current.id) {
    return version.id === restored?.id ? "Current, restored" : "Current";
  }
  if (version.id === restored?.beforeId) {
    return "Before restoring";
  }
  return version.number === 1 ? "First version" : "";
}

function useChosen(noteId: string, versionId: string) {
  const load = useCallback(
    () => readVersion(noteId, versionId),
    [noteId, versionId],
  );
  return useLoad(load);
}

interface PaneProps {
  noteId: string;
  version: VersionSummary;
  history: History;
  busy: boolean;
  onRestore: () => void;
  Text: StoredText;
}

interface BarProps {
  savedAt: string;
  /** The note as it is now, which there is nothing to restore. */
  current: boolean;
  only: boolean;
  comparing: boolean;
  onCompare: () => void;
  /** True until this version can be restored. */
  waiting: boolean;
  onRestore: () => void;
}

/** Says which text is shown, with what can be done with it. */
function Bar(props: BarProps) {
  const online = useOnline();
  if (props.current) {
    return (
      <div className="history-bar">
        <p>
          This is the note as it is now.
          {props.only && " It is the only version so far."}
        </p>
      </div>
    );
  }
  return (
    <div className="history-bar">
      <p>As it was: {when(props.savedAt)}</p>
      <label>
        <input
          type="checkbox"
          checked={props.comparing}
          onChange={props.onCompare}
        />{" "}
        Show what restoring would change
      </label>
      <button
        type="button"
        className="history-restore"
        disabled={props.waiting || !online}
        onClick={props.onRestore}
      >
        Restore this version
      </button>
      {!online && <span>Sonder is offline. Restore once it is back.</span>}
    </div>
  );
}

/** One version's text, and the button that brings it back. */
function Pane(props: PaneProps) {
  const { noteId, version, history, busy, onRestore, Text } = props;
  const { state, retry } = useChosen(noteId, version.id);
  const [comparing, setComparing] = useState(true);
  const current = version.id === history.current.id;

  return (
    <>
      <Bar
        savedAt={version.created_at}
        current={current}
        only={history.versions.length === 1}
        comparing={comparing}
        onCompare={() => {
          setComparing(!comparing);
        }}
        waiting={busy || state.kind !== "ready"}
        onRestore={onRestore}
      />
      {state.kind === "loading" && <p role="status">Loading this version…</p>}
      {state.kind === "failed" && (
        <div role="alert">
          <p>This version did not open.</p>
          <button type="button" className="history-more" onClick={retry}>
            Try again
          </button>
        </div>
      )}
      {state.kind === "ready" && (
        <Preview
          Text={Text}
          old={state.value.content}
          now={!current && comparing ? history.current.content : null}
        />
      )}
    </>
  );
}

interface Props {
  noteId: string;
  history: History;
  Text: StoredText;
  hasUnsent: () => boolean;
  /** The restored text is stored: read the history again. */
  onRestored: (content: Content) => void;
}

export function Versions(props: Props) {
  const { noteId, history, Text, hasUnsent, onRestored } = props;
  const [picked, setPicked] = useState<string | null>(null);
  const { outcome, busy, restore } = useRestore(
    { noteId, hasUnsent },
    (content) => {
      setPicked(null);
      onRestored(content);
    },
  );
  const { restored } = outcome;
  // The one before the current is what people most often come back for.
  const start = restored ? history.versions[0] : history.versions[1];
  const chosen =
    history.versions.find((version) => version.id === picked) ??
    start ??
    history.versions[0];
  const kept = new Set(restored ? [restored.beforeId] : []);

  return (
    <div className="history-body">
      <VersionList
        sittings={sittings(history.versions, kept)}
        chosenId={chosen.id}
        noteOf={(version) => noteOf(version, history, restored)}
        onChoose={setPicked}
      />
      <div className="history-reading">
        <div className="note-column">
          <p
            role={outcome.failed ? "alert" : "status"}
            className="history-said"
          >
            {outcome.message}
          </p>
          <Pane
            key={chosen.id}
            noteId={noteId}
            version={chosen}
            history={history}
            busy={busy}
            Text={Text}
            onRestore={() => {
              void restore(chosen.id, history.current.id);
            }}
          />
        </div>
      </div>
    </div>
  );
}
