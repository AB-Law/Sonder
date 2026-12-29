/** Edit, for two items: which of their names should stay. */
import { useState } from "react";

import { FormDialog } from "../../shared/FormDialog";
import type { Waiting } from "./reviewApi";

interface Props {
  card: Waiting;
  onChoose: (newer: boolean) => Promise<void>;
  onClose: () => void;
}

export function NameDialog({ card, onChoose, onClose }: Props) {
  const [newer, setNewer] = useState(false);
  const choices = [
    { name: card.first.name, isNewer: false },
    { name: card.second.name, isNewer: true },
  ];

  return (
    <FormDialog
      title="Which name should stay?"
      note="Your words are not changed."
      action="Approve with this name"
      onClose={onClose}
      onSave={async () => {
        await onChoose(newer);
        return "";
      }}
    >
      <fieldset>
        <legend className="sr-only">Name</legend>
        {choices.map(({ name, isNewer }) => (
          <label key={String(isNewer)} className="flex min-h-11 gap-2.5 py-2.5">
            <input
              type="radio"
              name="name"
              checked={newer === isNewer}
              onChange={() => {
                setNewer(isNewer);
              }}
            />
            {name}
          </label>
        ))}
      </fieldset>
    </FormDialog>
  );
}
