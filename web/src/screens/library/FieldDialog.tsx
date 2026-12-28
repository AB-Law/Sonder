import { useState } from "react";

import type { FieldDefinition, FieldKind } from "../../api/client";
import { FormDialog } from "../../shared/FormDialog";
import { CONTROL } from "../../shared/controlStyles";

export const KIND_NAMES: Record<FieldKind, string> = {
  text: "Text",
  number: "Number",
  date: "Date",
  choice: "Choice",
};

const KINDS: FieldKind[] = ["text", "number", "date", "choice"];
const LABEL = "grid gap-1.5 text-sm font-semibold";

/** Choices are typed with commas between them. Repeats are dropped. */
function choicesIn(words: string): string[] {
  const choices = words.split(",").map((choice) => choice.trim());
  return [...new Set(choices.filter((choice) => choice !== ""))];
}

interface PickerProps {
  kind: FieldKind;
  onPick: (kind: FieldKind) => void;
}

function KindPicker({ kind, onPick }: PickerProps) {
  return (
    <label className={LABEL}>
      Kind
      <select
        className={CONTROL}
        value={kind}
        onChange={(event) => {
          const picked = KINDS.find((each) => each === event.target.value);
          onPick(picked ?? "text");
        }}
      >
        {KINDS.map((each) => (
          <option key={each} value={each}>
            {KIND_NAMES[each]}
          </option>
        ))}
      </select>
    </label>
  );
}

interface Props {
  onSave: (field: FieldDefinition) => Promise<string>;
  onClose: () => void;
}

export function FieldDialog({ onSave, onClose }: Props) {
  const [name, setName] = useState("");
  const [kind, setKind] = useState<FieldKind>("text");
  const [words, setWords] = useState("");

  function save() {
    const choices = kind === "choice" ? choicesIn(words) : [];
    if (!name.trim() || (kind === "choice" && choices.length === 0)) {
      return Promise.resolve(
        "A field needs a name, and a choice needs choices.",
      );
    }
    const id = crypto.randomUUID();
    return onSave({ id, name: name.trim(), kind, choices });
  }

  return (
    <FormDialog
      title="Add a field"
      note="A field cannot be renamed or deleted yet."
      action="Add"
      onSave={save}
      onClose={onClose}
    >
      <label className={LABEL}>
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
      <KindPicker kind={kind} onPick={setKind} />
      {kind === "choice" && (
        <label className={LABEL}>
          Choices, separated by commas
          <input
            className={CONTROL}
            value={words}
            onChange={(event) => {
              setWords(event.target.value);
            }}
          />
        </label>
      )}
    </FormDialog>
  );
}
