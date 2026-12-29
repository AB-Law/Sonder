/** What you decided, each with the way back. */
import { useState } from "react";

import { BUTTON } from "../../shared/controlStyles";
import { splitApart, takeBack, type Decided } from "./reviewApi";
import { decidedLine, decidedTitle } from "./words";

const SPLIT = "Split. Every mention is back with its own name.";
const BACK = "Taken back. The question is in To decide again.";

/** A merge is split apart. Another answer is taken back. */
function wayBack({ id, outcome }: Decided) {
  if (outcome === "merged_by_hand") {
    return { label: "Split apart", words: SPLIT, send: () => splitApart(id) };
  }
  return outcome === "merged"
    ? { label: "Split apart", words: SPLIT, send: () => takeBack(id) }
    : { label: "Take back", words: BACK, send: () => takeBack(id) };
}

interface Props {
  decided: Decided[];
  onChanged: () => Promise<void>;
}

export function DecidedList({ decided, onChanged }: Props) {
  const [said, setSaid] = useState("");

  async function undo(item: Decided) {
    const { send, words } = wayBack(item);
    const done = await send();
    await onChanged();
    setSaid(done ? words : "That did not work. The list is up to date.");
  }

  return (
    <div className="grid gap-3">
      <p role="status" className="text-sm text-quiet">
        {said}
      </p>
      {decided.length === 0 ? (
        <p>Nothing decided yet.</p>
      ) : (
        <ul aria-label="Decided" className="border-t border-line">
          {decided.map((item) => (
            <li
              key={item.id}
              className="flex flex-wrap items-center justify-between gap-3 border-b border-line py-3"
            >
              <div className="min-w-0 wrap-anywhere">
                <strong>{decidedTitle(item)}</strong>
                <p className="text-[13px] text-quiet">{decidedLine(item)}</p>
              </div>
              <button
                type="button"
                className={BUTTON}
                aria-label={`${wayBack(item).label}: ${decidedTitle(item)}`}
                onClick={() => void undo(item)}
              >
                {wayBack(item).label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
