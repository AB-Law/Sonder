import { useState } from "react";

import { FormDialog } from "../../shared/FormDialog";
import { CONTROL } from "../../shared/controlStyles";

interface Props {
  title: string;
  note: string;
  /** What is there now, when renaming. */
  now?: string;
  action?: string;
  onSave: (name: string) => Promise<string>;
  onClose: () => void;
}

/** Asks for the name of a collection or type. */
export function NameDialog(props: Props) {
  const { title, note, onSave, onClose } = props;
  const [name, setName] = useState(props.now ?? "");

  return (
    <FormDialog
      title={title}
      note={note}
      action={props.action ?? "Create"}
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
