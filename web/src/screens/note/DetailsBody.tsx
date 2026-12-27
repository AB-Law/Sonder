import { TYPES_ADDRESS } from "../../shared/libraryAddress";
import { FieldInput } from "./FieldInput";
import { useNoteDetails } from "./useNoteDetails";

/** The type picker and the fields of the chosen type. */
export function DetailsBody({ noteId }: { noteId: string }) {
  const { state, retry, message, setType, setValue } = useNoteDetails(noteId);

  if (state.kind === "loading") {
    return <p aria-live="polite">Loading details…</p>;
  }
  if (state.kind === "failed") {
    return (
      <div role="alert">
        <p>Details did not load.</p>
        <button type="button" className="note-tool" onClick={retry}>
          Try again
        </button>
      </div>
    );
  }
  const { types, properties } = state.value;
  const chosen = types.find((type) => type.id === properties.type_id);
  return (
    <>
      <label className="details-field">
        Type
        <select
          value={properties.type_id ?? ""}
          onChange={(event) => void setType(event.target.value || null)}
        >
          <option value="">No type</option>
          {types.map((type) => (
            <option key={type.id} value={type.id}>
              {type.name}
            </option>
          ))}
        </select>
      </label>
      {chosen?.fields.map((field) => (
        <FieldInput
          key={field.id}
          field={field}
          stored={properties.values[field.id] ?? null}
          onSave={(value) => setValue(field.id, value)}
        />
      ))}
      <p aria-live="polite" className={message.failed ? "details-failed" : ""}>
        {message.words}
      </p>
      <a href={TYPES_ADDRESS}>
        {types.length === 0 ? "Make your first type" : "Edit types"}
      </a>
    </>
  );
}
