/** A note's earlier versions: reading them and restoring one. */
import { useCallback, type ReactNode } from "react";

import { openNote } from "../../shared/noteAddress";
import { PrimaryButton } from "../../shared/PrimaryButton";
import type { StoredContent, StoredText } from "../../shared/storedText";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { useLoad, type Loaded } from "../../shared/useLoad";
import { readHistory, type History } from "./historyApi";
import { Versions } from "./Versions";
import "./history.css";

function Message({ children }: { children: ReactNode }) {
  return <div className="history-message">{children}</div>;
}

interface BodyProps {
  noteId: string;
  state: Loaded<History | "missing">;
  onRetry: () => void;
  Text: StoredText;
  hasUnsent: () => boolean;
  onRead: (history: History | "missing") => void;
  onRestoredContent: (noteId: string, content: StoredContent) => void;
}

function Failed({ onRetry }: { onRetry: () => void }) {
  const [title, words] = navigator.onLine
    ? [
        "History did not open",
        "Sonder is not answering. Nothing you wrote is lost.",
      ]
    : [
        "History needs the connection",
        "Older versions cannot be opened or restored until it is back.",
      ];
  return (
    <Message>
      <div role="alert" className="grid justify-items-start gap-4">
        <h1 className="font-writing text-4xl">{title}</h1>
        <p className="text-quiet">{words}</p>
        <PrimaryButton onClick={onRetry}>Try again</PrimaryButton>
      </div>
    </Message>
  );
}

function Body(props: BodyProps) {
  const { noteId, state, onRetry, Text, onRead, onRestoredContent } = props;
  const { hasUnsent } = props;
  if (state.kind === "loading") {
    return (
      <Message>
        <p role="status">Loading versions…</p>
      </Message>
    );
  }
  if (state.kind === "failed") {
    return <Failed onRetry={onRetry} />;
  }
  if (state.value === "missing") {
    return (
      <Message>
        <h1 className="font-writing text-4xl">There is no such note</h1>
        <p className="text-quiet">Nothing is stored at this address.</p>
      </Message>
    );
  }
  return (
    <Versions
      noteId={noteId}
      history={state.value}
      Text={Text}
      hasUnsent={hasUnsent}
      onRestored={(content) => {
        onRestoredContent(noteId, content);
        // Read again without the loading state, so the message stays.
        void readHistory(noteId).then((history) => {
          if (history) {
            onRead(history);
          }
        });
      }}
    />
  );
}

type Props = Pick<
  BodyProps,
  "noteId" | "Text" | "hasUnsent" | "onRestoredContent"
>;

export function HistoryScreen(props: Props) {
  const { noteId, Text, hasUnsent, onRestoredContent } = props;
  useDocumentTitle("History · Sonder");
  const load = useCallback(() => readHistory(noteId), [noteId]);
  const { state, retry, replace } = useLoad(load);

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
        <span className="text-quiet">History</span>
      </header>
      <Body
        noteId={noteId}
        state={state}
        onRetry={retry}
        Text={Text}
        hasUnsent={hasUnsent}
        onRead={replace}
        onRestoredContent={onRestoredContent}
      />
    </main>
  );
}
