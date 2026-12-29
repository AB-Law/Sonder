import type { LocalState, LocalStatus } from "../../api/client";
import { BUTTON } from "../../shared/controlStyles";
import { chooseLocalModel } from "./aiSettingsApi";
import { localModelName } from "./aiWords";
import { Section } from "./Section";
import { CHOICE, LABEL, NOTE, ROW, ROWS } from "./styles";
import type { Change } from "./useAiSettings";

const STATES: Record<
  LocalState,
  { title: string; told: (model: string) => string }
> = {
  running: {
    title: "Running",
    told: () =>
      "Can read every note you have not marked “No AI”. Nothing leaves your computer.",
  },
  off: {
    title: "Not running",
    told: () => "Open Ollama, the free program that runs AI on your computer.",
  },
  no_model: {
    title: "Model not downloaded",
    told: (model) => `In a terminal, run: ollama pull ${model}`,
  },
  not_local: {
    title: "Not used",
    told: () =>
      "This address or model is not on your computer, so Sonder sends it nothing.",
  },
};

interface Props {
  local: LocalStatus;
  change: Change;
  onCheck: () => void;
}

export function LocalSection({ local, change, onCheck }: Props) {
  const { title, told } = STATES[local.state];
  const trouble = local.state === "running" ? "" : "text-danger";

  return (
    <Section id="local-name" title="On this computer">
      <div className={`${ROWS} ${ROW}`}>
        <div className="min-w-0 flex-1 basis-60">
          <p className={`font-semibold ${trouble}`}>{title}</p>
          <p className={NOTE}>{told(local.model)}</p>
        </div>
        <label className={LABEL}>
          Model
          <select
            className={CHOICE}
            value={local.model}
            onChange={(event) =>
              void change(
                chooseLocalModel(event.target.value),
                "Model on this computer saved.",
              )
            }
          >
            {local.models.map((model) => (
              <option key={model} value={model}>
                {localModelName(model)}
              </option>
            ))}
          </select>
        </label>
        <button type="button" className={BUTTON} onClick={onCheck}>
          Check again
        </button>
      </div>
    </Section>
  );
}
