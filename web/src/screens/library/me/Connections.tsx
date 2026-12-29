/** The New and Kept lists, with the last answer and its Undo above them. */
import { useEffect, useRef, useState } from "react";

import { BUTTON, CHOSEN } from "../../../shared/controlStyles";
import { ConnectionCard } from "./ConnectionCard";
import type { Connection, Me } from "./meApi";
import { listOf, type Said, type View } from "./useConnections";

const NOTHING = {
  new: ["Nothing new", "New connections appear here as you write."],
  kept: ["Nothing kept yet", "Press Keep on a connection to hold on to it."],
} as const;

/** Takes the keyboard after an answer, since the card that had it has gone. */
function LastAnswer({ said, onUndo }: { said: Said; onUndo: () => void }) {
  const undo = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    undo.current?.focus();
  }, [said]);

  return (
    <div className="flex items-center justify-between gap-3 text-sm text-quiet">
      <p role="status">{said.words}</p>
      {said.undo && (
        <button ref={undo} type="button" className={BUTTON} onClick={onUndo}>
          Undo
        </button>
      )}
    </div>
  );
}

interface Props {
  me: Me;
  said: Said | null;
  onAnswer: (one: Connection, to: "kept" | "rejected") => void;
  onUndo: () => void;
}

export function Connections({ me, said, onAnswer, onUndo }: Props) {
  const [view, setView] = useState<View>("new");
  const localRuns = me.running === "both";
  const lists = {
    new: listOf("new", me.connections, localRuns),
    kept: listOf("kept", me.connections, localRuns),
  };
  const look = `min-h-11 cursor-pointer rounded-lg px-3.5 text-sm font-medium ${CHOSEN}`;

  return (
    <div className="grid gap-2">
      <div role="group" aria-label="Which connections" className="flex gap-1">
        {(["new", "kept"] as const).map((each) => (
          <button
            key={each}
            type="button"
            className={look}
            aria-pressed={view === each}
            onClick={() => {
              setView(each);
            }}
          >
            {each === "new" ? "New" : "Kept"} ({lists[each].length})
          </button>
        ))}
      </div>
      {said && <LastAnswer said={said} onUndo={onUndo} />}
      <div>
        {lists[view].map((one) => (
          <ConnectionCard
            key={one.connection_id}
            connection={one}
            sources={me.sources}
            onAnswer={(to) => {
              onAnswer(one, to);
            }}
          />
        ))}
      </div>
      {lists[view].length === 0 && (
        <div className="border-t border-line py-6">
          <h2 className="font-writing text-2xl">{NOTHING[view][0]}</h2>
          <p className="text-quiet">{NOTHING[view][1]}</p>
        </div>
      )}
    </div>
  );
}
