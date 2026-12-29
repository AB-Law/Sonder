import type { SavedKey } from "../../api/client";
import type { Everything } from "./aiSettingsApi";
import { COMPANIES } from "./aiWords";
import { KeyRow } from "./KeyRow";
import { Section } from "./Section";
import { NOTE, ROWS } from "./styles";
import type { Change } from "./useAiSettings";

interface Props {
  keys: SavedKey[];
  change: Change;
  refresh: () => Promise<Everything | null>;
}

export function KeysSection({ keys, change, refresh }: Props) {
  return (
    <Section id="keys-name" title="Cloud AI keys">
      <p className={NOTE}>
        A key is a password from the AI company. That company bills you for what
        you use.
      </p>
      <ul className={ROWS}>
        {COMPANIES.map((company) => (
          <KeyRow
            key={company}
            company={company}
            saved={keys.find((saved) => saved.company === company)}
            change={change}
            onSaved={async () => {
              const found = await refresh();
              return found?.settings.keys.find(
                (saved) => saved.company === company,
              );
            }}
          />
        ))}
      </ul>
    </Section>
  );
}
