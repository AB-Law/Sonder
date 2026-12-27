import { useId, useState } from "react";

import type { FieldDefinition } from "../../api/client";
import type { Value } from "./detailsApi";

interface Props {
  field: FieldDefinition;
  stored: Value;
  onSave: (value: Value) => Promise<boolean>;
}

function toValue(field: FieldDefinition, text: string): Value {
  if (text === "") {
    return null;
  }
  return field.kind === "number" ? Number(text) : text;
}

/** One field. A choice is saved when picked, the rest on leaving or Enter. */
export function FieldInput({ field, stored, onSave }: Props) {
  const id = useId();
  const [text, setText] = useState(String(stored ?? ""));
  const [saved, setSaved] = useState(String(stored ?? ""));
  const [bad, setBad] = useState(false);

  async function save(next: string, unreadable = false) {
    // A browser gives "" for half a date, which must not empty the field.
    setBad(unreadable);
    if (unreadable || next === saved) {
      return;
    }
    if (await onSave(toValue(field, next))) {
      setSaved(next);
    }
  }

  return (
    <div className="details-field">
      <label htmlFor={id}>{field.name}</label>
      {field.kind === "choice" ? (
        <select
          id={id}
          value={text}
          onChange={(event) => {
            setText(event.target.value);
            void save(event.target.value);
          }}
        >
          <option value="">Not set</option>
          {field.choices?.map((choice) => (
            <option key={choice}>{choice}</option>
          ))}
        </select>
      ) : (
        <input
          id={id}
          type={field.kind}
          step={field.kind === "number" ? "any" : undefined}
          maxLength={10_000}
          value={text}
          aria-invalid={bad}
          onChange={(event) => {
            setText(event.target.value);
          }}
          onBlur={(event) => {
            void save(text, event.target.validity.badInput);
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              void save(text, event.currentTarget.validity.badInput);
            }
          }}
        />
      )}
      {bad && <p role="alert">This is not a {field.kind}. Nothing changed.</p>}
    </div>
  );
}
