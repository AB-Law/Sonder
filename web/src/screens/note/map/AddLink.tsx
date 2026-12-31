/** "Add a note": find one by name, or make it, and link it. */
import { ChoiceLabel } from "../ChoiceLabel";
import { asKind, KINDS } from "../../../shared/linkKinds";
import { useAddLink, type Adding } from "./useAddLink";

const LIST = "map-choices";

type State = ReturnType<typeof useAddLink>;

function said({ open, targets, choices }: State): string {
  if (!open) {
    return "";
  }
  if (targets.kind !== "ready") {
    return targets.kind === "loading"
      ? "Looking for notes"
      : "Notes could not be read";
  }
  if (targets.notes.length === 0) {
    return "No note has that name";
  }
  return choices.length === 1
    ? "1 choice"
    : `${String(choices.length)} choices`;
}

function Choices({ state }: { state: State }) {
  const { choices, index, choose } = state;
  return (
    <ul
      id={LIST}
      className="map-choices"
      role="listbox"
      aria-label="Notes to link"
      hidden={choices.length === 0}
    >
      {choices.map((choice, at) => (
        <li
          key={choice.kind === "note" ? choice.target.noteId : choice.kind}
          id={`${LIST}-${String(at)}`}
          role="option"
          aria-selected={at === index}
          // Keeps the cursor in the box, ready for the next note.
          onMouseDown={(event) => {
            event.preventDefault();
          }}
          onClick={() => {
            choose(choice);
          }}
        >
          <ChoiceLabel choice={choice} />
        </li>
      ))}
    </ul>
  );
}

export function AddLink(props: Adding) {
  const state = useAddLink(props);
  const { words, setWords, kind, setKind, choices, index } = state;
  const row = choices.length > 0 ? `${LIST}-${String(index)}` : undefined;
  return (
    <form
      className="map-add"
      onSubmit={(event) => {
        event.preventDefault();
        state.pick();
      }}
    >
      <input
        className="map-field"
        role="combobox"
        aria-label="Note to add to the map"
        aria-expanded={choices.length > 0}
        aria-controls={LIST}
        aria-activedescendant={row}
        aria-autocomplete="list"
        autoComplete="off"
        placeholder="Add a note"
        maxLength={200}
        value={words}
        onChange={(event) => {
          setWords(event.target.value);
        }}
        onKeyDown={state.onKeyDown}
      />
      <select
        className="map-field"
        aria-label="How this note relates to it"
        value={kind}
        onChange={(event) => {
          setKind(asKind(event.target.value) ?? "relates_to");
        }}
      >
        {Object.entries(KINDS).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>
      <button type="submit" className="map-tool">
        Add
      </button>
      <p className="map-said" aria-live="polite">
        {said(state)}
      </p>
      <Choices state={state} />
    </form>
  );
}
