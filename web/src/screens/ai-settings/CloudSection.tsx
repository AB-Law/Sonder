import type { AiSettings, Company, LocalStatus } from "../../api/client";
import { chooseModel, chooseWhere } from "./aiSettingsApi";
import type { Everything } from "./aiSettingsApi";
import { cloudModelName, COMPANIES, COMPANY_NAMES } from "./aiWords";
import { KeyRow } from "./KeyRow";
import { LimitSection } from "./LimitSection";
import { LocalSection } from "./LocalSection";
import { SearchModelSection } from "./SearchModelSection";
import { Section } from "./Section";
import { CHOICE, LABEL, NOTE, ROWS } from "./styles";
import type { Change } from "./useAiSettings";

const OWN = "own_server";

interface Props {
  settings: AiSettings;
  change: Change;
}

/** Turns to a company, or to a server of your own that is online. */
async function choose(next: string, settings: AiSettings): Promise<boolean> {
  const company = COMPANIES.find((one) => one === next);
  if (!company) {
    return chooseWhere(OWN);
  }
  if (company !== settings.company && !(await chooseModel(company, ""))) {
    return false;
  }
  return settings.runs_on === OWN ? chooseWhere("cloud") : true;
}

function Service({ settings, change }: Props) {
  const { runs_on: runsOn, company, can_choose_where: canChoose } = settings;

  return (
    <label className={LABEL}>
      Service{" "}
      <select
        className={CHOICE}
        value={runsOn === OWN ? OWN : company}
        onChange={(event) => {
          const next = choose(event.target.value, settings);
          void change(next, "Cloud AI choice saved.");
        }}
      >
        {COMPANIES.map((one) => (
          <option key={one} value={one}>
            {COMPANY_NAMES[one]}
          </option>
        ))}
        {canChoose !== false && (
          <option value={OWN}>Your own online server</option>
        )}
      </select>
    </label>
  );
}

function Model({ settings, change }: Props) {
  const { company, model, models } = settings;
  const save = (company: Company, name: string) =>
    void change(chooseModel(company, name), "Cloud AI choice saved.");

  return (
    <label className={LABEL}>
      Model{" "}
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
  );
}

interface SectionProps {
  value: Everything;
  change: Change;
  refresh: () => Promise<Everything | null>;
}

function CompanyParts({ value, change, refresh }: SectionProps) {
  const { settings, spending } = value;
  const { company, keys } = settings;
  const saved = keys.find((key) => key.company === company);

  return (
    <>
      <ul className={ROWS}>
        <KeyRow
          key={company}
          company={company}
          saved={saved}
          change={change}
          onSaved={async () => {
            const found = await refresh();
            return found?.settings.keys.find((key) => key.company === company);
          }}
        />
      </ul>
      {saved && <Model settings={settings} change={change} />}
      <p className={NOTE}>
        A key is a password from the AI company. That company bills you for what
        you use. If it fails, Sonder does not switch to another by itself.
      </p>
      {saved && <LimitSection spending={spending} change={change} />}
    </>
  );
}

function ownServer(local: LocalStatus, change: Change) {
  return (
    <LocalSection
      key={JSON.stringify(local)}
      title="Your own online server"
      runsOn={OWN}
      local={local}
      change={change}
    />
  );
}

export function CloudSection({ value, change, refresh }: SectionProps) {
  const { settings, local } = value;

  return (
    <>
      <Section id="cloud-name" title="Cloud AI">
        <Service settings={settings} change={change} />
        {settings.runs_on !== OWN && (
          <CompanyParts value={value} change={change} refresh={refresh} />
        )}
      </Section>
      {settings.runs_on === OWN ? (
        ownServer(local, change)
      ) : (
        <SearchModelSection
          settings={settings}
          change={change}
          refresh={refresh}
        />
      )}
    </>
  );
}
