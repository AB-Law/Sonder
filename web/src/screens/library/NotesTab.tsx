import { useState } from "react";

import { groupNamed } from "../../shared/groupApi";
import { notesAddress, type Chosen } from "../../shared/libraryAddress";
import { ChosenNotes } from "./ChosenNotes";
import { NameDialog } from "./NameDialog";
import { BUTTON, CHOSEN, CONTROL } from "./styles";
import { useGroups, type Groups } from "./useBrowse";
import { Waiting } from "./Waiting";

function goTo(chosen: Chosen) {
  window.location.hash = notesAddress(chosen);
}

interface FilterProps {
  groups: Groups;
  chosen: Chosen;
  onNew: () => void;
}

function Filters({ groups, chosen, onNew }: FilterProps) {
  return (
    <>
      <div
        role="group"
        aria-label="Collection"
        className="flex flex-wrap gap-1"
      >
        {groups.collections.map(({ id, name }) => (
          <button
            key={id}
            type="button"
            aria-pressed={chosen.collection === id}
            className={`${BUTTON} ${CHOSEN}`}
            onClick={() => {
              const collection = chosen.collection === id ? null : id;
              goTo({ ...chosen, collection });
            }}
          >
            {name}
          </button>
        ))}
        <button type="button" className={BUTTON} onClick={onNew}>
          + New collection
        </button>
      </div>
      <label className="grid max-w-60 gap-1.5 text-sm font-semibold">
        Label
        <select
          className={CONTROL}
          value={chosen.label ?? ""}
          onChange={(event) => {
            goTo({ ...chosen, label: event.target.value || null });
          }}
        >
          <option value="">Any</option>
          {groups.labels.map(({ id, name }) => (
            <option key={id} value={id}>
              #{name}
            </option>
          ))}
        </select>
      </label>
    </>
  );
}

export function NotesTab({ chosen }: { chosen: Chosen }) {
  const { state, retry, replace } = useGroups();
  const [adding, setAdding] = useState(false);

  async function create(name: string) {
    const made = await groupNamed("collections", name);
    if (!made || state.kind !== "ready") {
      return "The collection was not created. Try again.";
    }
    const others = state.value.collections.filter(({ id }) => id !== made.id);
    replace({ ...state.value, collections: [...others, made] });
    goTo({ ...chosen, collection: made.id });
    return "";
  }

  return (
    <>
      <h1 className="font-display text-[44px] leading-none">Library</h1>
      {state.kind !== "ready" ? (
        <Waiting state={state.kind} what="the Library" onRetry={retry} />
      ) : (
        <>
          <Filters
            groups={state.value}
            chosen={chosen}
            onNew={() => {
              setAdding(true);
            }}
          />
          {chosen.collection || chosen.label ? (
            <ChosenNotes chosen={chosen} />
          ) : (
            <p className="text-quiet">
              Choose a collection or a label to see its notes.
            </p>
          )}
        </>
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
