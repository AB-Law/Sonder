import type { AiSettings, Company } from "../../api/client";
import { chooseModel } from "./aiSettingsApi";
import { cloudModelName, COMPANIES, COMPANY_NAMES } from "./aiWords";
import { Section } from "./Section";
import { CHOICE, LABEL, NOTE, TROUBLE } from "./styles";
import type { Change } from "./useAiSettings";

interface Props {
  settings: AiSettings;
  change: Change;
}

export function CloudChoice({ settings, change }: Props) {
  const { company, model, models, keys } = settings;
  const hasKey = (one: Company) => keys.some((key) => key.company === one);
  const save = (next: Company, name: string) =>
    void change(chooseModel(next, name), "Cloud AI choice saved.");

  return (
    <Section id="use-name" title="Which cloud AI to use">
      <div className="flex flex-wrap gap-4">
        <label className={LABEL}>
          Company
          <select
            className={CHOICE}
            value={company}
            onChange={(event) => {
              const next = COMPANIES.find((one) => one === event.target.value);
              if (next) {
                save(next, "");
              }
            }}
          >
            {COMPANIES.map((one) => (
              <option key={one} value={one} disabled={!hasKey(one)}>
                {COMPANY_NAMES[one]}
                {hasKey(one) ? "" : " (add a key first)"}
              </option>
            ))}
          </select>
        </label>
        <label className={LABEL}>
          Model
          <select
            className={CHOICE}
            value={model}
            onChange={(event) => {
              save(company, event.target.value);
            }}
          >
            {models
              .filter((choice) => choice.company === company)
              .map((choice) => (
                <option key={choice.model} value={choice.model}>
                  {cloudModelName(choice.model ?? "")}
                </option>
              ))}
          </select>
        </label>
      </div>
      {!hasKey(company) && (
        <p className={TROUBLE}>
          {COMPANY_NAMES[company]} has no key, so no cloud AI is used. Add one,
          or choose the other company.
        </p>
      )}
      <p className={NOTE}>
        If it fails, Sonder does not switch to the other company by itself.
      </p>
    </Section>
  );
}
