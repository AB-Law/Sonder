import { useState, type SyntheticEvent } from "react";

import type { Spending } from "../../api/client";
import { BUTTON } from "../../shared/controlStyles";
import { setCap } from "./aiSettingsApi";
import { asDollars, fromDollars, monthWords } from "./aiWords";
import { Section } from "./Section";
import { CHOICE, LABEL, NOTE } from "./styles";
import type { Change } from "./useAiSettings";

const HIGHEST_DOLLARS = 1000;

interface Props {
  spending: Spending;
  change: Change;
}

export function LimitSection({ spending, change }: Props) {
  const { spent_microdollars: spent, cap_microdollars: cap } = spending;
  const [typed, setTyped] = useState(() => String(fromMicro(cap)));
  const { month } = monthWords(spending);

  function submit(event: SyntheticEvent) {
    event.preventDefault();
    void change(setCap(fromDollars(Number(typed))), "Limit saved.");
  }

  return (
    <Section id="spend-name" title="Monthly limit">
      <p>
        <strong>${asDollars(spent)}</strong> spent of ${asDollars(cap)} in{" "}
        {month}
      </p>
      <progress
        className="h-2 w-full appearance-none overflow-hidden rounded bg-panel [&::-moz-progress-bar]:bg-accent [&::-webkit-progress-bar]:bg-panel [&::-webkit-progress-value]:bg-accent"
        max={Math.max(cap, 1)}
        value={Math.min(spent, Math.max(cap, 1))}
        aria-label="Spent this month"
      />
      <form className="flex flex-wrap items-center gap-2" onSubmit={submit}>
        <label className={LABEL}>
          Limit in US dollars
          <input
            type="number"
            min={0}
            max={HIGHEST_DOLLARS}
            step="0.01"
            required
            className={`${CHOICE} w-28`}
            value={typed}
            onChange={(event) => {
              setTyped(event.target.value);
            }}
          />
        </label>
        <button type="submit" className={BUTTON}>
          Save
        </button>
      </form>
      <p className={NOTE}>
        One limit for both companies. The amount is Sonder's estimate; the
        company's bill is the final word.
      </p>
    </Section>
  );
}

function fromMicro(microdollars: number): number {
  return Number(asDollars(microdollars));
}
