import { notesAddress, type Chosen } from "../../shared/libraryAddress";
import { Filters } from "./Filters";
import { NoteListing } from "./NoteListing";
import { useChoices } from "./useBrowse";
import { Waiting } from "./Waiting";

export function NotesTab({ chosen }: { chosen: Chosen }) {
  const { state, retry } = useChoices();

  return (
    <>
      <h1 className="font-display text-[44px] leading-none">Library</h1>
      <p className="text-quiet">
        Every note you have written, whichever space it is in. The journal and
        the Inbox are elsewhere.
      </p>
      {state.kind !== "ready" ? (
        <Waiting state={state.kind} what="the Library" onRetry={retry} />
      ) : (
        <div className="grid content-start gap-x-10 gap-y-5 lg:grid-cols-[230px_minmax(0,1fr)]">
          <Filters choices={state.value} chosen={chosen} />
          <div className="grid min-w-0 content-start gap-5">
            <NoteListing key={notesAddress(chosen)} chosen={chosen} />
          </div>
        </div>
      )}
    </>
  );
}
