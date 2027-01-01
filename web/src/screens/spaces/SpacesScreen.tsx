import { WIDE_PAGE } from "../../shared/pageStyle";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import type { Loaded } from "../../shared/useLoad";
import { useOnline } from "../../shared/useOnline";
import { NewSpaceDialog } from "./NewSpaceDialog";
import { SpaceRows } from "./SpaceRows";
import type { ListedSpace } from "./spacesApi";
import { useSpaces } from "./useSpaces";
import "./spaces.css";

interface ListingProps {
  state: Loaded<ListedSpace[]>;
  online: boolean;
  onRetry: () => void;
  onNew: () => void;
}

function NewSpaceButton({
  online,
  onNew,
}: Omit<ListingProps, "state" | "onRetry">) {
  return (
    <PrimaryButton busy={!online} onClick={online ? onNew : () => undefined}>
      New space
    </PrimaryButton>
  );
}

function Failed({ onRetry }: { onRetry: () => void }) {
  return (
    <div role="alert" className="grid justify-items-start gap-3">
      <h1 className="font-display text-[44px] leading-none">
        Spaces did not open
      </h1>
      <p>Sonder is not answering. Nothing you wrote is lost.</p>
      <PrimaryButton onClick={onRetry}>Try again</PrimaryButton>
    </div>
  );
}

interface SpacesProps {
  spaces: ListedSpace[] | null;
  online: boolean;
  onNew: () => void;
}

/** What has been read: the rows, or the invitation to make the first space. */
function Spaces({ spaces, online, onNew }: SpacesProps) {
  if (spaces === null) {
    return (
      <p role="status" className="text-quiet">
        Loading the spaces…
      </p>
    );
  }
  if (spaces.length > 0) {
    return <SpaceRows spaces={spaces} />;
  }
  return (
    <div className="grid justify-items-start gap-3 border-t border-line pt-6">
      <h2 className="font-writing text-2xl">No spaces yet</h2>
      <p>Gather a story, a piece of research or a trip in one place.</p>
      <NewSpaceButton online={online} onNew={onNew} />
    </div>
  );
}

/** The heading, and the spaces once they have been read. */
function Listing({ state, online, onRetry, onNew }: ListingProps) {
  if (state.kind === "failed") {
    return <Failed onRetry={onRetry} />;
  }
  const spaces = state.kind === "ready" ? state.value : null;
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <h1 className="font-display text-[44px] leading-none">Spaces</h1>
        {spaces && spaces.length > 0 && (
          <NewSpaceButton online={online} onNew={onNew} />
        )}
      </div>
      <p className="text-quiet">
        Your projects. Each has its own overview, for one thing you are working
        on.
      </p>
      <Spaces spaces={spaces} online={online} onNew={onNew} />
    </>
  );
}

/** Every space, and making a new one from a template. */
export function SpacesScreen() {
  useDocumentTitle("Spaces · Sonder");
  const { state, retry, making, made, open, add, close } = useSpaces();
  const online = useOnline();

  return (
    <main className={WIDE_PAGE}>
      {!online && (
        <p
          role="status"
          className="rounded-[10px] border border-line px-3.5 py-3"
        >
          Sonder is offline. New spaces can be made when the connection is back.
        </p>
      )}
      <Listing state={state} online={online} onRetry={retry} onNew={open} />
      <p role="status" className="text-sm text-quiet">
        {made && `Made ${made.name}`}
      </p>
      {making && <NewSpaceDialog onMade={add} onClose={close} />}
    </main>
  );
}
