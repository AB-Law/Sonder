/** Below the filters: the start, loading, failed or the results. */
import type { FoundNote } from "../../api/client";
import { PrimaryButton } from "../../shared/PrimaryButton";
import type { Loaded } from "../../shared/useLoad";
import { Results } from "./Results";

export interface Answer {
  words: string;
  matches: FoundNote[];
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
  return <Results matches={state.value.matches} query={state.value.words} />;
}
