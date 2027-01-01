import type { AiSettings, LocalStatus } from "../../api/client";
import { LocalSection } from "./LocalSection";
import { searchWords } from "./ownModelWords";
import { Section } from "./Section";
import { NOTE, ROWS } from "./styles";
import type { Change } from "./useAiSettings";

interface Props {
  settings: AiSettings;
  local: LocalStatus;
  change: Change;
}

function searchTold({ settings, local }: Props): string {
  if (settings.runs_on === "cloud" && settings.search_model !== "") {
    return "Private notes are searched by meaning only with bge-m3.";
  }
  if (settings.can_choose_where === false) {
    return "Runs on the Sonder server. Nothing goes to a company.";
  }
  if (settings.runs_on === "own_server") {
    return "Never uses an online server. It needs bge-m3 on your computer.";
  }
  return searchWords(local);
}

/** What happens to the notes that a company never gets. */
function notesTold({ settings, local }: Props): string {
  if (settings.can_choose_where === false) {
    return "AI does not read them unless you allow a page.";
  }
  if (settings.runs_on === "own_server") {
    return "Not sent to your online server unless you allow a page.";
  }
  return local.state === "running"
    ? `Read by ${local.model} on your computer.`
    : "Waiting until a model on your computer can read them.";
}

function Row({ title, told }: { title: string; told: string }) {
  return (
    <div className="border-b border-line py-3">
      <p className="font-semibold">{title}</p>
      <p className={NOTE}>{told}</p>
    </div>
  );
}

export function PrivateSection(props: Props) {
  const { settings, local, change } = props;
  const canSetUp =
    settings.can_choose_where !== false && settings.runs_on === "cloud";

  return (
    <Section id="private-name" title="Private notes">
      <div className={ROWS}>
        <Row title="Journal and Inbox" told={notesTold(props)} />
        <Row title="Search by meaning" told={searchTold(props)} />
      </div>
      {canSetUp && (
        <details>
          <summary className="cursor-pointer py-3 text-accent">
            Set up a model on this computer for them
          </summary>
          <LocalSection
            key={JSON.stringify(local)}
            title="Model for private notes"
            runsOn="cloud"
            local={local}
            change={change}
          />
        </details>
      )}
    </Section>
  );
}
