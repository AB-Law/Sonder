import { useState } from "react";

import { groupNamed } from "../../shared/groupApi";
import { notesAddress, type Chosen } from "../../shared/libraryAddress";
import { Filters } from "./Filters";
import { NameDialog } from "./NameDialog";
import { NoteListing } from "./NoteListing";
import { useChoices } from "./useBrowse";
import { Waiting } from "./Waiting";

export function NotesTab({ chosen }: { chosen: Chosen }) {
  const { state, retry, replace } = useChoices();
  const [adding, setAdding] = useState(false);

  async function create(name: string) {
    const made = await groupNamed("collections", name);
    if (!made || state.kind !== "ready") {
      return "The collection was not created. Try again.";
    }
    const others = state.value.collections.filter(({ id }) => id !== made.id);
    replace({ ...state.value, collections: [...others, made] });
    window.location.hash = notesAddress({ ...chosen, collection: made.id });
    return "";
  }

  return (
    <>
      <h1 className="font-display text-[44px] leading-none">Library</h1>
      <p className="text-quiet">
        Everything you have written, apart from the journal and the Inbox.
      </p>
      {state.kind !== "ready" ? (
        <Waiting state={state.kind} what="the Library" onRetry={retry} />
      ) : (
        <div className="grid content-start gap-x-10 gap-y-5 lg:grid-cols-[230px_minmax(0,1fr)]">
          <Filters
            choices={state.value}
            chosen={chosen}
            onNew={() => {
              setAdding(true);
            }}
          />
          <div className="grid min-w-0 content-start gap-5">
            <NoteListing key={notesAddress(chosen)} chosen={chosen} />
          </div>
        </div>
      )}
      {adding && (
        <NameDialog
          title="New collection"
          note="A note can be in many."
          onSave={create}
          onClose={() => {
            setAdding(false);
          }}
        />
      )}
    </>
  );
}
