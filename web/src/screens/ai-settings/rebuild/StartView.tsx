import { useState } from "react";

import { PrimaryButton } from "../../../shared/PrimaryButton";
import { CHOICE, LABEL } from "../styles";
import { Heading } from "./Heading";
import type { Choice, RebuildOptions } from "./rebuildApi";
import {
  cloudChoiceName,
  cloudCost,
  cloudDetails,
  counted,
  duration,
} from "./rebuildWords";
import type { Ended } from "./useRebuild";

const ENDED: Record<NonNullable<Ended>, string> = {
  cancelled:
    "Stopped. Nothing changed: you still have the results you had before.",
  kept: "Kept today's results. The new ones are thrown away.",
};

const PROMISES = [
  "Your notes are never changed.",
  "Your approvals, rejections and merges are applied to the new set.",
  "You keep using Sonder, with today's results, until you choose.",
];

function Cost({
  choice,
  options,
}: {
  choice: Choice;
  options: RebuildOptions;
}) {
  const { local, cloud } = options;
  if (choice === "cloud" && cloud) {
    return (
      <p>
        <strong>{cloudCost(cloud)}</strong> {cloudDetails(cloud)}
      </p>
    );
  }
  return (
    <p>
      <strong>No cost.</strong> {counted(local.notes, "note")},{" "}
      {duration(local.minutes)}. Your computer may be slower meanwhile.
    </p>
  );
}

interface Props {
  options: RebuildOptions;
  ended: Ended;
  onStart: (choice: Choice) => Promise<boolean>;
}

export function StartView({ options, ended, onStart }: Props) {
  const [choice, setChoice] = useState<Choice>("local");
  const [busy, setBusy] = useState(false);

  async function begin() {
    if (busy) {
      return;
    }
    setBusy(true);
    await onStart(choice);
    setBusy(false);
  }

  return (
    <>
      {ended && (
        <p role="status" className="rounded-lg bg-panel px-4 py-3">
          {ENDED[ended]}
        </p>
      )}
      <Heading focus={ended !== null}>Read everything again</Heading>
      <p className="text-quiet">
        Useful after choosing a better model. AI reads all your notes into a
        second set of results. You compare the two, then keep one.
      </p>
      <ul className="list-disc pl-5">
        {PROMISES.map((promise) => (
          <li key={promise}>{promise}</li>
        ))}
      </ul>
      <label className={LABEL}>
        Read with
        <select
          className={CHOICE}
          value={choice}
          onChange={(event) => {
            setChoice(event.target.value === "cloud" ? "cloud" : "local");
          }}
        >
          <option value="local">AI on this computer</option>
          {options.cloud && (
            <option value="cloud">{cloudChoiceName(options.cloud)}</option>
          )}
        </select>
      </label>
      <Cost choice={choice} options={options} />
      <div>
        <PrimaryButton busy={busy} onClick={() => void begin()}>
          Start reading
        </PrimaryButton>
      </div>
    </>
  );
}
