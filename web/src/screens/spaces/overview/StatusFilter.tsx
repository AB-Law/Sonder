import {
  isStatus,
  STATUS_ORDER,
  STATUSES,
  type NoteStatus,
} from "../../../shared/noteStatus";
import { CONTROL } from "../../../shared/controlStyles";

/** Null shows every note. */
export type Wanted = NoteStatus | null;

interface Props {
  wanted: Wanted;
  onChange: (wanted: Wanted) => void;
}

export function StatusFilter({ wanted, onChange }: Props) {
  return (
    <label className="flex items-center gap-2 justify-self-start text-sm text-quiet">
      Status
      <select
        className={CONTROL}
        value={wanted ?? ""}
        onChange={(event) => {
          const { value } = event.target;
          onChange(isStatus(value) ? value : null);
        }}
      >
        <option value="">Any</option>
        {STATUS_ORDER.map((status) => (
          <option key={status} value={status}>
            {STATUSES[status].word}
          </option>
        ))}
      </select>
    </label>
  );
}
