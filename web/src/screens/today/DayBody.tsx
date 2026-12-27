/** Under the date: the page itself, or why it is not there. */
import { PREFERENCES_ADDRESS } from "../../session/address";
import { PrimaryButton } from "../../shared/PrimaryButton";
import type { DayState } from "./useDay";

interface Props {
  state: Exclude<DayState, { kind: "ready" }>;
  onRetry: () => void;
}

export function DayBody({ state, onRetry }: Props) {
  switch (state.kind) {
    case "loading":
      return (
        <div role="status" className="note-outline">
          <span className="sr-only">Loading the page</span>
          <span aria-hidden="true" />
          <span aria-hidden="true" />
          <span aria-hidden="true" />
        </div>
      );
    case "no-time-zone":
      return (
        <div role="alert" className="grid justify-items-start gap-4">
          <p>Sonder needs your time zone to know which day it is.</p>
          <a href={PREFERENCES_ADDRESS} className="text-accent underline">
            Choose your time zone
          </a>
        </div>
      );
    case "failed":
      return (
        <div role="alert" className="grid justify-items-start gap-4">
          <p>
            This page did not open. Sonder is not answering. What you wrote
            before is safe where it was saved.
          </p>
          <PrimaryButton onClick={onRetry}>Try again</PrimaryButton>
        </div>
      );
  }
}
