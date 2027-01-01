/**
 * What the notes can be narrowed by: a column beside them on a wide screen,
 * and fields above them on a narrow one.
 */
import { notesAddress, type Chosen } from "../../shared/libraryAddress";
import { BUTTON, CHOSEN, CONTROL } from "../../shared/controlStyles";
import { TWO_COLUMNS } from "../../shared/pageStyle";
import { useMediaQuery } from "../../shared/useMediaQuery";
import type { Choices } from "./useBrowse";

const ROW =
  "min-h-11 cursor-pointer rounded-lg px-3 text-left text-sm wrap-anywhere";
const HEADING = "mb-1 text-sm font-semibold";

function goTo(chosen: Chosen) {
  window.location.hash = notesAddress(chosen);
}

interface Props {
  choices: Choices;
  chosen: Chosen;
  onNew: () => void;
}

function Collections({ choices, chosen, onNew }: Props) {
  const wide = useMediaQuery(TWO_COLUMNS);
  const look = wide ? ROW : BUTTON;
  const tabs = [{ id: null, name: "All notes" }, ...choices.collections];
  return (
    <div
      role="group"
      aria-label="Collection"
      className={wide ? "grid" : "flex flex-wrap gap-1"}
    >
      {tabs.map(({ id, name }) => (
        <button
          key={id ?? "all"}
          type="button"
          aria-pressed={chosen.collection === id}
          className={`${look} ${CHOSEN}`}
          onClick={() => {
            goTo({ ...chosen, collection: id });
          }}
        >
          {name}
        </button>
      ))}
      <button type="button" className={`${look} text-accent`} onClick={onNew}>
        + New collection
      </button>
    </div>
  );
}

interface PickProps {
  name: string;
  value: string;
  options: { value: string; name: string }[];
  onPick: (value: string) => void;
}

function Dropdown({ name, value, options, onPick }: PickProps) {
  return (
    <label className="flex items-center gap-2 text-sm font-semibold">
      {name}
      <select
        className={CONTROL}
        value={value}
        onChange={(event) => {
          onPick(event.target.value);
        }}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.name}
          </option>
        ))}
      </select>
    </label>
  );
}

/** Every choice in sight, where there is a column for them. */
function Rows({ name, value, options, onPick }: PickProps) {
  return (
    <div role="group" aria-label={name} className="grid">
      <h2 className={HEADING}>{name}</h2>
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={value === option.value}
          className={`${ROW} ${CHOSEN}`}
          onClick={() => {
            onPick(option.value);
          }}
        >
          {option.name}
        </button>
      ))}
    </div>
  );
}

export function Filters(props: Props) {
  const { choices, chosen } = props;
  const wide = useMediaQuery(TWO_COLUMNS);
  const Short = wide ? Rows : Dropdown;
  return (
    <div className={wide ? "grid content-start gap-6" : "flex flex-wrap gap-3"}>
      <Collections {...props} />
      <Short
        name="Type"
        value={chosen.type ?? ""}
        options={[
          { value: "", name: "Any" },
          ...choices.types.map(({ id, name }) => ({ value: id, name })),
          { value: "none", name: "No type" },
        ]}
        onPick={(type) => {
          goTo({ ...chosen, type: type || null });
        }}
      />
      {/* There can be very many labels, so they stay in a list that opens. */}
      <Dropdown
        name="Label"
        value={chosen.label ?? ""}
        options={[
          { value: "", name: "Any" },
          ...choices.labels.map(({ id, name }) => ({
            value: id,
            name: `#${name}`,
          })),
        ]}
        onPick={(label) => {
          goTo({ ...chosen, label: label || null });
        }}
      />
      <Short
        name="Order"
        value={chosen.order}
        options={[
          { value: "recent", name: "Recently edited" },
          { value: "title", name: "Title A to Z" },
        ]}
        onPick={(order) => {
          goTo({ ...chosen, order: order === "title" ? "title" : "recent" });
        }}
      />
    </div>
  );
}
