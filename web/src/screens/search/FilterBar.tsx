import { allTypes } from "../../shared/typeApi";
import { useLoad } from "../../shared/useLoad";
import { NO_FILTERS, toWhen, type Filters } from "./filters";

const FIELD =
  "min-h-11 rounded-[10px] border border-control bg-panel px-2 text-ink";
const LABEL = "flex items-center gap-1.5 text-sm text-quiet";

interface Props {
  filters: Filters;
  onChange: (filters: Filters) => void;
}

/** Without the types, search still works: only "Any" is offered. */
function TypeFilter({ filters, onChange }: Props) {
  const { state } = useLoad(allTypes);
  const types = state.kind === "ready" ? state.value : [];
  return (
    <label className={LABEL}>
      Type
      <select
        className={FIELD}
        // A chosen type stays chosen while the list is still on its way.
        key={state.kind}
        value={filters.type}
        onChange={(event) => {
          onChange({ ...filters, type: event.target.value });
        }}
      >
        <option value="">Any</option>
        {types.map((type) => (
          <option key={type.id} value={type.id}>
            {type.name}
          </option>
        ))}
      </select>
    </label>
  );
}

function DayFilter({
  label,
  end,
  filters,
  onChange,
}: Props & { label: string; end: "from" | "to" }) {
  return (
    <label className={LABEL}>
      {label}
      <input
        type="date"
        className={FIELD}
        value={filters[end]}
        onChange={(event) => {
          onChange({ ...filters, [end]: event.target.value });
        }}
      />
    </label>
  );
}

export function FilterBar({ filters, onChange }: Props) {
  const filtered = filters.type !== "" || filters.when !== "";
  return (
    <div className="flex flex-wrap gap-2">
      <TypeFilter filters={filters} onChange={onChange} />
      <label className={LABEL}>
        Created
        <select
          className={FIELD}
          value={filters.when}
          onChange={(event) => {
            onChange({ ...filters, when: toWhen(event.target.value) });
          }}
        >
          <option value="">Any time</option>
          <option value="week">Past week</option>
          <option value="month">Past month</option>
          <option value="range">Between two dates</option>
        </select>
      </label>
      {filters.when === "range" && (
        <>
          <DayFilter
            label="From"
            end="from"
            filters={filters}
            onChange={onChange}
          />
          <DayFilter
            label="To"
            end="to"
            filters={filters}
            onChange={onChange}
          />
        </>
      )}
      {filtered && (
        <button
          type="button"
          className="min-h-11 cursor-pointer px-2 text-sm text-accent underline"
          onClick={() => {
            onChange(NO_FILTERS);
          }}
        >
          Clear filters
        </button>
      )}
    </div>
  );
}
