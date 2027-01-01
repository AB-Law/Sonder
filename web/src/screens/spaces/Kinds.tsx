/** The kinds of notes a space holds, in the writer's own words. */
import { useId, type KeyboardEvent } from "react";

import { CONTROL } from "../../shared/controlStyles";

export interface Kind {
  key: string;
  name: string;
}

interface Props {
  kinds: Kind[];
  /** What is typed and not yet added. */
  typed: string;
  onType: (typed: string) => void;
  onAdd: () => void;
  onRemove: (kind: Kind) => void;
}

export function Kinds({ kinds, typed, onType, onAdd, onRemove }: Props) {
  const id = useId();

  function add(event: KeyboardEvent) {
    // Enter on an empty box sends the form, as it does everywhere.
    if (event.key === "Enter" && typed.trim()) {
      event.preventDefault();
      onAdd();
    }
  }

  return (
    <div className="grid gap-1.5">
      <label htmlFor={id} className="text-sm font-semibold">
        What goes in it?
      </label>
      <small id={`${id}-means`} className="text-[13px] text-quiet">
        Each kind becomes a list in the space. Type one and press Enter.
      </small>
      {kinds.length > 0 && (
        <ul className="flex flex-wrap gap-2">
          {kinds.map((kind) => (
            <li
              key={kind.key}
              className="flex items-center rounded-lg bg-panel pl-3 text-sm"
            >
              <span className="wrap-anywhere">{kind.name}</span>
              <button
                type="button"
                className="min-h-11 min-w-11 cursor-pointer text-quiet hover:text-ink"
                aria-label={`Remove ${kind.name}`}
                onClick={() => {
                  onRemove(kind);
                }}
              >
                ×
              </button>
            </li>
          ))}
        </ul>
      )}
      <input
        id={id}
        className={CONTROL}
        maxLength={100}
        aria-describedby={`${id}-means`}
        value={typed}
        onChange={(event) => {
          onType(event.target.value);
        }}
        onKeyDown={add}
      />
    </div>
  );
}
