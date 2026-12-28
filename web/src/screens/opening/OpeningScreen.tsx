import { Notice } from "../../shared/Notice";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { useDocumentTitle } from "../../shared/useDocumentTitle";

/** While the app is asked who is here, or when it does not answer. */
export function OpeningScreen({ onRetry }: { onRetry?: () => void }) {
  useDocumentTitle("Sonder");

  return (
    <main className="grid min-h-[calc(100dvh-var(--bar-height,0px))] place-content-center justify-items-center gap-4 p-6 text-center">
      <h1 className="font-display text-4xl text-accent">Sonder</h1>
      {onRetry ? (
        <>
          <Notice>
            Sonder is not answering. Check that it is running, then try again.
          </Notice>
          <PrimaryButton onClick={onRetry}>Try again</PrimaryButton>
        </>
      ) : (
        <p role="status" className="text-quiet">
          Opening…
        </p>
      )}
    </main>
  );
}
