/** "Finding your views": its switch, and what it cost this month. */
import { useState } from "react";

import type { ViewFinding } from "../../api/client";
import { BUTTON } from "../../shared/controlStyles";
import { useLoad } from "../../shared/useLoad";
import { asDollars } from "./aiWords";
import { Section } from "./Section";
import { NOTE } from "./styles";
import type { Change } from "./useAiSettings";
import { readViewFinding, turnViewFinding } from "./viewsApi";

interface Props {
  change: Change;
}

interface SwitchProps extends Props {
  value: ViewFinding;
  replace: (value: ViewFinding) => void;
}

function Switch({ value, replace, change }: SwitchProps) {
  const [saving, setSaving] = useState(false);
  const spent = "$" + asDollars(value.spent_microdollars);

  async function turn(on: boolean) {
    setSaving(true);
    const said = `Finding your views is ${on ? "on" : "off"}.`;
    if (await change(turnViewFinding(on), said)) {
      replace({ ...value, on });
    }
    setSaving(false);
  }

  return (
    <>
      <label className="flex min-h-11 items-center gap-3">
        <input
          type="checkbox"
          role="switch"
          className="size-5 accent-accent"
          checked={value.on}
          aria-busy={saving}
          onChange={(event) => {
            // Not disabled while saving, which would drop the keyboard focus.
            if (!saving) {
              void turn(event.target.checked);
            }
          }}
        />
        Find my views
      </label>
      {value.on ? (
        <p>
          <strong>{spent}</strong> of this month’s spending went on finding
          views
        </p>
      ) : (
        <>
          <p>
            <strong>{spent}</strong> went on finding views this month, before it
            was turned off
          </p>
          <p className={NOTE}>
            Off. No new views are found. Views already found stay.
          </p>
        </>
      )}
    </>
  );
}

export function ViewsSection({ change }: Props) {
  const { state, retry, replace } = useLoad(readViewFinding);

  return (
    <Section id="views-name" title="Finding your views">
      <p className={NOTE}>
        AI picks out what you have said you think about a topic, so the topic’s
        note can show it over time. Private words are not sent to a company
        unless you allow the page.
      </p>
      {state.kind === "ready" && (
        <Switch value={state.value} replace={replace} change={change} />
      )}
      {state.kind === "failed" && (
        <div role="alert" className="grid justify-items-start gap-2">
          <p>This setting did not load.</p>
          <button type="button" className={BUTTON} onClick={retry}>
            Try again
          </button>
        </div>
      )}
    </Section>
  );
}
