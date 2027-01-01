import type { RunsOn } from "../../api/client";
import { chooseWhere } from "./aiSettingsApi";
import type { Change } from "./useAiSettings";

const PLACES: { value: RunsOn; label: string }[] = [
  { value: "computer", label: "On my computer" },
  { value: "cloud", label: "In the cloud" },
];

interface Props {
  runsOn: RunsOn;
  change: Change;
}

/** The one choice that decides which settings are shown. */
export function WhereSection({ runsOn, change }: Props) {
  // A server of your own online is one of the cloud services.
  const shown = runsOn === "computer" ? "computer" : "cloud";

  return (
    <fieldset className="grid gap-2">
      <legend className="mb-2 font-writing text-2xl font-medium">
        Where should AI run?
      </legend>
      <div className="grid grid-cols-2 gap-1 rounded-[10px] border border-control p-1">
        {PLACES.map(({ value, label }) => (
          <label
            key={value}
            className="flex min-h-11 cursor-pointer items-center justify-center rounded-lg font-semibold text-quiet has-[:checked]:bg-accent has-[:checked]:text-on-accent has-[:focus-visible]:outline-2"
          >
            <input
              type="radio"
              name="runs-on"
              className="sr-only"
              checked={shown === value}
              onChange={() =>
                void change(chooseWhere(value), `AI now runs: ${label}.`)
              }
            />
            {label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
