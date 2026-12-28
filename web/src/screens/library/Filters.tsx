import type { ReactNode } from "react";

import { notesAddress, type Chosen } from "../../shared/libraryAddress";
import { BUTTON, CHOSEN, CONTROL } from "../../shared/controlStyles";
import type { Choices } from "./useBrowse";

function goTo(chosen: Chosen) {
  window.location.hash = notesAddress(chosen);
}

interface Props {
  choices: Choices;
  chosen: Chosen;
  onNew: () => void;
}

function Collections({ choices, chosen, onNew }: Props) {
  const tabs = [{ id: null, name: "All notes" }, ...choices.collections];
  return (
    <div role="group" aria-label="Collection" className="flex flex-wrap gap-1">
      {tabs.map(({ id, name }) => (
        <button
          key={id ?? "all"}
          type="button"
          aria-pressed={chosen.collection === id}
          className={`${BUTTON} ${CHOSEN}`}
          onClick={() => {
            goTo({ ...chosen, collection: id });
          }}
        >
          {name}
        </button>
      ))}
      <button type="button" className={BUTTON} onClick={onNew}>
        + New collection
      </button>
    </div>
  );
}

interface PickProps {
  name: string;
  value: string;
  onPick: (value: string) => void;
  children: ReactNode;
}

function Pick({ name, value, onPick, children }: PickProps) {
  return (
    <label className="flex items-center gap-2 text-sm font-semibold">
      {name}
      <select
        className={CONTROL}
        value={value}
        onChange={(event) => {
          onPick(event.target.value);
        }}
      >
        {children}
      </select>
    </label>
  );
}

export function Filters(props: Props) {
  const { choices, chosen } = props;
  return (
    <>
      <Collections {...props} />
      <div className="flex flex-wrap gap-3">
        <Pick
          name="Type"
          value={chosen.type ?? ""}
          onPick={(type) => {
            goTo({ ...chosen, type: type || null });
          }}
        >
          <option value="">Any</option>
          {choices.types.map(({ id, name }) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
          <option value="none">No type</option>
        </Pick>
        <Pick
          name="Label"
          value={chosen.label ?? ""}
          onPick={(label) => {
            goTo({ ...chosen, label: label || null });
          }}
        >
          <option value="">Any</option>
          {choices.labels.map(({ id, name }) => (
            <option key={id} value={id}>
              #{name}
            </option>
          ))}
        </Pick>
        <Pick
          name="Order"
          value={chosen.order}
          onPick={(order) => {
            goTo({ ...chosen, order: order === "title" ? "title" : "recent" });
          }}
        >
          <option value="recent">Recently edited</option>
          <option value="title">Title A to Z</option>
        </Pick>
      </div>
    </>
  );
}
