import { PrimaryButton } from "../../shared/PrimaryButton";

interface Props {
  state: "loading" | "failed";
  /** What is being read, such as "types". */
  what: string;
  onRetry: () => void;
}

/** A part of the Library that is loading, or did not open. */
export function Waiting({ state, what, onRetry }: Props) {
  if (state === "loading") {
    return (
      <p role="status" className="text-quiet">
        Loading {what}…
      </p>
    );
  }
  return (
    <div role="alert" className="grid justify-items-start gap-3">
      <p>
        Sonder is not answering, so {what} did not open. Nothing you wrote is
        lost.
      </p>
      <PrimaryButton onClick={onRetry}>Try again</PrimaryButton>
    </div>
  );
}
