/** What the writer is building, which AI reads along with the space's notes. */
import { useId } from "react";

import { CONTROL } from "../../shared/controlStyles";

interface Props {
  value: string;
  onChange: (value: string) => void;
  onBlur?: () => void;
}

export function About({ value, onChange, onBlur }: Props) {
  const id = useId();
  return (
    <div className="grid gap-1.5">
      <label htmlFor={id} className="text-sm font-semibold">
        What are you building?
      </label>
      <textarea
        id={id}
        className={`${CONTROL} py-2`}
        rows={3}
        maxLength={2000}
        placeholder="For example: a mystery novel set in a harbour town, or an app I want to build and who it is for."
        aria-describedby={`${id}-means`}
        value={value}
        onChange={(event) => {
          onChange(event.target.value);
        }}
        onBlur={onBlur}
      />
      <small id={`${id}-means`} className="text-[13px] text-quiet">
        AI reads this along with the notes in this space. Cloud AI sees it only
        with notes it is already allowed to read.
      </small>
    </div>
  );
}
