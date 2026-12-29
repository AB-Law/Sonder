import { useState } from "react";

import { BUTTON } from "../../../shared/controlStyles";
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { ChangeList } from "./ChangeList";
import { ConfirmDialog } from "./ConfirmDialog";
import { Heading } from "./Heading";
import type { Comparison, Found } from "./rebuildApi";
import { counted, keptWords } from "./rebuildWords";
import type { Rebuild } from "./useRebuild";

const ROWS = [
  { of: "items", name: "People, places and ideas" },
  { of: "links", name: "Links AI made" },
  { of: "questions", name: "Questions waiting for you" },
] as const;

const CELL = "border-b border-line px-2 py-2.5 text-right";

function Totals({ comparison }: { comparison: Comparison }) {
  const { current, new: after } = comparison;
  return (
    <table className="w-full border-collapse">
      <thead>
        <tr>
          <td className={CELL} />
          <th scope="col" className={CELL}>
            Today
          </th>
          <th scope="col" className={CELL}>
            New
          </th>
        </tr>
      </thead>
      <tbody>
        {ROWS.map(({ of, name }) => (
          <tr key={of}>
            <th scope="row" className={`${CELL} !text-left font-normal`}>
              {name}
            </th>
            <td className={CELL}>{current[of]}</td>
            <td className={CELL}>{after[of]}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

interface Props {
  view: Extract<Found, { kind: "compare" }>;
  rebuild: Rebuild;
}

export function CompareView({ view, rebuild }: Props) {
  const [asking, setAsking] = useState<"accept" | "discard" | null>(null);
  const { comparison, failed } = view;

  return (
    <>
      <Heading focus>What would change</Heading>
      <p className="text-quiet">
        Nothing has changed yet. Compare, then keep one set.
      </p>
      <Totals comparison={comparison} />
      <p>
        <strong>{keptWords(comparison.answers_kept)}</strong> Links you made
        yourself are not touched.
      </p>
      {failed > 0 && (
        <p className="text-sm text-quiet">
          {counted(failed, "note")} could not be read. If you use the new
          results, Sonder tries again.
        </p>
      )}
      <ChangeList title="Added" changes={comparison.added} />
      <ChangeList title="Gone" changes={comparison.gone} />
      <div className="flex flex-wrap gap-2.5 border-t border-line pt-4">
        <PrimaryButton
          onClick={() => {
            setAsking("accept");
          }}
        >
          Use the new results
        </PrimaryButton>
        <button
          type="button"
          className={BUTTON}
          onClick={() => {
            setAsking("discard");
          }}
        >
          Keep today's results
        </button>
      </div>
      {asking && (
        <ConfirmDialog
          about={asking}
          onYes={
            asking === "accept" ? rebuild.accept : () => rebuild.drop("kept")
          }
          onClose={() => {
            setAsking(null);
          }}
        />
      )}
    </>
  );
}
