import { useState } from "react";

import { FormDialog } from "../../shared/FormDialog";
import { CONTROL } from "../../shared/controlStyles";

interface Props {
  title: string;
  note: string;
  onSave: (name: string) => Promise<string>;
  onClose: () => void;
}

/** Asks for the name of a new collection or type. */
export function NameDialog({ title, note, onSave, onClose }: Props) {
  const [name, setName] = useState("");

  return (
    <FormDialog
      title={title}
      note={note}
      action="Create"
      onSave={() =>
        name.trim()
          ? onSave(name.trim())
          : Promise.resolve("Give it a name first.")
      }
      onClose={onClose}
    >
      <label className="grid gap-1.5 text-sm font-semibold">
        Name
        <input
          className={CONTROL}
          maxLength={100}
          value={name}
          onChange={(event) => {
            setName(event.target.value);
          }}
        />
      </label>
    </FormDialog>
  );
}
