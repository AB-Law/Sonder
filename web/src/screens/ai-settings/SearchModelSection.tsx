import type { AiSettings } from "../../api/client";
import { chooseSearchModel, type Everything } from "./aiSettingsApi";
import { KeyRow } from "./KeyRow";
import { Section } from "./Section";
import { CHOICE, LABEL, NOTE, ROWS, TROUBLE } from "./styles";
import type { Change } from "./useAiSettings";

interface Props {
  settings: AiSettings;
  change: Change;
  refresh: () => Promise<Everything | null>;
}

/** OpenAI's key is asked for here when the service above is another one. */
function MissingKey({ change, refresh }: Omit<Props, "settings">) {
  return (
    <>
      <p className={TROUBLE}>Add an OpenAI key, or nothing is sent to it.</p>
      <ul className={ROWS}>
        <KeyRow
          company="openai"
          saved={undefined}
          change={change}
          onSaved={async () => {
            const found = await refresh();
            return found?.settings.keys.find((key) => key.company === "openai");
          }}
        />
      </ul>
    </>
  );
}

/** Which model turns writing into numbers for search by meaning. */
export function SearchModelSection({ settings, change, refresh }: Props) {
  const { search_model: chosen, search_models: models, company } = settings;
  const hasKey = settings.keys.some((key) => key.company === "openai");
  const own =
    settings.can_choose_where === false
      ? "bge-m3, on the Sonder server"
      : "bge-m3, on your computer";

  return (
    <Section id="search-name" title="Search by meaning">
      <label className={LABEL}>
        Search model{" "}
        <select
          className={CHOICE}
          value={chosen}
          onChange={(event) => {
            const next = chooseSearchModel(event.target.value);
            void change(next, "Search model saved.");
          }}
        >
          <option value="">{own}</option>
          {models.map((model) => (
            <option key={model} value={model}>
              OpenAI {model}
            </option>
          ))}
        </select>
      </label>
      {chosen !== "" && (
        <p className={NOTE}>
          Your search words and the notes the cloud may read go to OpenAI. It
          counts toward the monthly limit. Private notes stay with bge-m3.
        </p>
      )}
      {chosen !== "" && !hasKey && company !== "openai" && (
        <MissingKey change={change} refresh={refresh} />
      )}
    </Section>
  );
}
