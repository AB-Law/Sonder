/** Two versions of one note: read both, and keep one. */
import { useCallback, type ReactNode } from "react";

import { openHistory } from "../../shared/historyAddress";
import { openNote } from "../../shared/noteAddress";
import { PrimaryButton } from "../../shared/PrimaryButton";
import type { StoredContent, StoredText } from "../../shared/storedText";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { useLoad, type Loaded } from "../../shared/useLoad";
import { useOnline } from "../../shared/useOnline";
import { readConflict, type Found } from "./conflictApi";
import { Sides } from "./Sides";
import { useChoose, type Outcome, type Side } from "./useChoose";
import "./conflict.css";

const KEPT: Record<Side, string> = {
  latest: "Kept the version saved last",
  other: "Kept the other version",
};

/** Ways on, once there is nothing left to choose here. */
function Onward({ noteId }: { noteId: string }) {
  return (
    <div className="conflict-onward">
      <PrimaryButton
        onClick={() => {
          openNote(noteId);
        }}
      >
        Open the note
      </PrimaryButton>
      <button
        type="button"
        className="conflict-history"
        onClick={() => {
          openHistory(noteId);
        }}
      >
        See history
      </button>
    </div>
  );
}

function Settled({ noteId, kept }: { noteId: string; kept: Side | null }) {
  return (
    <>
      <h1 role="status">{kept ? KEPT[kept] : "Nothing to choose"}</h1>
      <p>
        {kept
          ? "The other one is in the note’s history, so you can still copy from it."
          : "This note has no versions waiting for a choice."}
      </p>
      <Onward noteId={noteId} />
    </>
  );
}

function Problem(props: { title: string; words: string; retry?: () => void }) {
  return (
    <div role="alert">
      <h1>{props.title}</h1>
      <p>{props.words}</p>
      {props.retry && (
        <PrimaryButton onClick={props.retry}>Try again</PrimaryButton>
      )}
    </div>
  );
}

interface BodyProps {
  noteId: string;
  state: Loaded<Found>;
  outcome: Outcome;
  online: boolean;
  retry: () => void;
  choices: (conflict: Exclude<Found, string>) => ReactNode;
}

function Body({ noteId, state, outcome, online, retry, choices }: BodyProps) {
  if (state.kind === "loading") {
    return <p role="status">Loading both versions…</p>;
  }
  if (state.kind === "failed") {
    return (
      <Problem
        title="The versions did not open"
        words="Sonder is not answering. Both versions are safe."
        retry={retry}
      />
    );
  }
  if (state.value === "missing") {
    return (
      <Problem
        title="There is no such note"
        words="Nothing is stored at this address."
      />
    );
  }
  if (state.value === "none") {
    return <Settled noteId={noteId} kept={outcome.kept} />;
  }
  return (
    <>
      <h1>Two versions of this note</h1>
      <p>
        This note was changed on two devices. Keep one. The other stays in its
        history.
      </p>
      {!online && (
        <p role="alert" className="conflict-said">
          Sonder is offline. Both versions are safe. Choose when the connection
          is back.
        </p>
      )}
      {outcome.kept && (
        <p role="status" className="conflict-said">
          {KEPT[outcome.kept]}. There is another version to choose about.
        </p>
      )}
      {outcome.problem && (
        <p role="alert" className="conflict-said">
          {outcome.problem}
        </p>
      )}
      {choices(state.value)}
    </>
  );
}

interface Props {
  noteId: string;
  Text: StoredText;
  /** Sends what is waiting, and says whether any of it is still unsent. */
  hasUnsent: (noteId: string) => Promise<boolean>;
  onKept: (noteId: string, content: StoredContent) => void;
}

export function ConflictScreen({ noteId, Text, hasUnsent, onKept }: Props) {
  useDocumentTitle("Two versions · Sonder");
  const online = useOnline();
  const load = useCallback(async () => {
    // What was just typed belongs in one of the two.
    await hasUnsent(noteId);
    return readConflict(noteId);
  }, [noteId, hasUnsent]);
  const { state, retry, replace } = useLoad(load);
  // Read again without the loading state, so what was said stays.
  const reload = () => {
    void readConflict(noteId).then((found) => {
      if (found) {
        replace(found);
      }
    });
  };
  const { outcome, choose } = useChoose({ noteId, hasUnsent, onKept, reload });

  return (
    <main className="note">
      <header className="note-head">
        <button
          type="button"
          className="note-tool"
          onClick={() => {
            openNote(noteId);
          }}
        >
          ← Back to the note
        </button>
        <span className="text-quiet">Two versions</span>
      </header>
      <div className="conflict">
        <Body
          noteId={noteId}
          state={state}
          outcome={outcome}
          online={online}
          retry={retry}
          choices={(conflict) => (
            <Sides
              // A new pair starts on its first version.
              key={`${conflict.latest.id}${conflict.other.id}`}
              conflict={conflict}
              Text={Text}
              disabled={!online || outcome.busy}
              onKeep={(side) => {
                choose(conflict, side);
              }}
            />
          )}
        />
      </div>
    </main>
  );
}
