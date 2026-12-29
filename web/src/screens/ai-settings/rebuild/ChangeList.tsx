import { useState } from "react";

import type { Change } from "./rebuildApi";
import { changeSource, changeTitle } from "./rebuildWords";

const FIRST = 5;

/** What only one of the two sets has. A long list starts short. */
export function ChangeList({
  title,
  changes,
}: {
  title: string;
  changes: Change[];
}) {
  const [all, setAll] = useState(false);
  const shown = all ? changes : changes.slice(0, FIRST);

  return (
    <details open>
      <summary className="min-h-11 cursor-pointer font-writing text-2xl font-medium">
        {title} ({changes.length})
      </summary>
      {changes.length === 0 && (
        <p className="text-[13px] text-quiet">Nothing.</p>
      )}
      <ul className="border-t border-line">
        {shown.map((change, index) => (
          <li
            key={`${String(index)} ${changeTitle(change)}`}
            className="border-b border-line py-3 wrap-anywhere"
          >
            <p className="font-semibold">{changeTitle(change)}</p>
            <p className="text-[13px] text-quiet">{changeSource(change)}</p>
          </li>
        ))}
      </ul>
      {!all && changes.length > FIRST && (
        <button
          type="button"
          className="min-h-11 cursor-pointer text-accent underline underline-offset-4"
          onClick={() => {
            setAll(true);
          }}
        >
          Show all {changes.length}
        </button>
      )}
    </details>
  );
}
