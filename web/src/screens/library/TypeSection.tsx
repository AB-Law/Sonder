import type { NoteType } from "../../api/client";
import { KIND_NAMES } from "./FieldDialog";
import { BUTTON } from "../../shared/controlStyles";

interface Props {
  type: NoteType;
  onChange: (kind: "field" | "rename" | "delete") => void;
}

/** One type and its fields. */
export function TypeSection({ type, onChange }: Props) {
  return (
    <section className="grid justify-items-start gap-2 border-b border-line pb-5">
      <h2 className="font-writing text-2xl font-medium">{type.name}</h2>
      <ul aria-label={`Fields of ${type.name}`} className="w-full">
        {type.fields.map((field) => (
          <li
            key={field.id}
            className="flex flex-wrap justify-between gap-x-4 py-1.5"
          >
            <span>{field.name}</span>
            <span className="text-quiet">
              {KIND_NAMES[field.kind]}
              {field.kind === "choice" &&
                `: ${(field.choices ?? []).join(", ")}`}
            </span>
          </li>
        ))}
      </ul>
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          className={BUTTON}
          aria-label={`Add a field to ${type.name}`}
          onClick={() => {
            onChange("field");
          }}
        >
          + Add a field
        </button>
        <button
          type="button"
          className={BUTTON}
          aria-label={`Rename ${type.name}`}
          onClick={() => {
            onChange("rename");
          }}
        >
          Rename
        </button>
        <button
          type="button"
          className={BUTTON}
          aria-label={`Delete ${type.name}`}
          onClick={() => {
            onChange("delete");
          }}
        >
          Delete
        </button>
      </div>
    </section>
  );
}
