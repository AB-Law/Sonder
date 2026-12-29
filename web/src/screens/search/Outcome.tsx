/** Below the filters: the start, loading, failed or the results. */
import type { SearchReply } from "../../api/client";
import { PrimaryButton } from "../../shared/PrimaryButton";
import type { Loaded } from "../../shared/useLoad";
import { Results } from "./Results";

export interface Answer extends SearchReply {
  words: string;
}

function Start() {
  return (
    <div className="border-t border-line py-10">
      <h2 className="font-writing text-2xl font-medium">
        Search everything you wrote
      </h2>
      <p>Journal, Inbox and notes. It runs in your own copy of Sonder.</p>
    </div>
  );
}

function Loading() {
  return (
    <div aria-hidden="true" className="grid gap-5 border-t border-line py-5">
      {["w-2/3", "w-full", "w-1/2", "w-5/6"].map((width) => (
        <span key={width} className={`block h-4 rounded bg-panel ${width}`} />
      ))}
    </div>
  );
}

function Failed({ onRetry }: { onRetry: () => void }) {
  return (
    <div role="alert" className="grid justify-items-start gap-3">
      <h2 className="font-writing text-2xl font-medium">Search did not run</h2>
      <p>
        {navigator.onLine
          ? "Sonder is not answering. Nothing you wrote is lost."
          : "Sonder is offline. Search needs the connection. Nothing you wrote is lost."}
      </p>
      <PrimaryButton onClick={onRetry}>Try again</PrimaryButton>
    </div>
  );
}

/** Read out when it appears: these results are by words only. */
export function MeaningOff({ state }: { state: Loaded<Answer> }) {
  const off = state.kind === "ready" && state.value.meaning === "unavailable";
  return (
    <div aria-live="polite" className="empty:-mt-3">
      {off && (
        <p className="rounded-[10px] bg-panel px-3.5 py-2.5 text-sm">
          AI on this computer is not running, so this shows matching words only.
        </p>
      )}
    </div>
  );
}

interface Props {
  typed: boolean;
  state: Loaded<Answer>;
  onRetry: () => void;
}

export function Outcome({ typed, state, onRetry }: Props) {
  if (!typed) {
    return <Start />;
  }
  if (state.kind === "failed") {
    return <Failed onRetry={onRetry} />;
  }
  // An answer for no words is left over from before anything was typed.
  if (state.kind === "loading" || !state.value.words) {
    return <Loading />;
  }
  const { notes, meaning, words } = state.value;
  return <Results matches={notes} meaning={meaning} query={words} />;
}
