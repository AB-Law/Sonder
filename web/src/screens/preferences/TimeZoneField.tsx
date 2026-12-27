import { useId } from "react";

/** The browser's list, plus the chosen name if the list calls it something else. */
function zoneNames(chosen: string): string[] {
  const names = new Set([...Intl.supportedValuesOf("timeZone"), "UTC", chosen]);
  return [...names].sort();
}

interface Props {
  value: string;
  onChange: (value: string) => void;
  /** Nothing is stored yet, so what shows is only the computer's zone. */
  unsaved: boolean;
}

export function TimeZoneField({ value, onChange, unsaved }: Props) {
  const id = useId();
  const noteId = `${id}-note`;

  return (
    <div className="grid gap-1.5">
      <label htmlFor={id} className="text-sm font-semibold">
        Time zone
      </label>
      <select
        id={id}
        value={value}
        onChange={(event) => {
          onChange(event.target.value);
        }}
        aria-describedby={noteId}
        className="min-h-12 w-full rounded-[10px] border border-control bg-panel px-3.5"
      >
        {zoneNames(value).map((name) => (
          <option key={name} value={name}>
            {name.replaceAll("_", " ")}
          </option>
        ))}
      </select>
      <p id={noteId} className="text-sm text-quiet">
        {unsaved
          ? "Not saved yet. This is your computer's time zone."
          : "Decides when your day starts and ends."}
      </p>
    </div>
  );
}
