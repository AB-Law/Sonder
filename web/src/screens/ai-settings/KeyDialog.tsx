import { useState } from "react";

import type { Company } from "../../api/client";
import { CONTROL } from "../../shared/controlStyles";
import { FormDialog } from "../../shared/FormDialog";
import { saveKey, type KeySaved } from "./aiSettingsApi";
import { COMPANY_NAMES } from "./aiWords";

const PROBLEMS: Record<KeySaved, string> = {
  saved: "",
  "not-a-key": "This does not look like an API key. Paste the whole key.",
  failed: "Not saved, because Sonder did not answer. Try again.",
};

interface Props {
  company: Company;
  onSaved: () => void;
  onClose: () => void;
}

/** The only place a key is typed. It is forgotten when this closes. */
export function KeyDialog({ company, onSaved, onClose }: Props) {
  const [key, setKey] = useState("");

  async function save() {
    const saved = await saveKey(company, key);
    if (saved === "saved") {
      onSaved();
    }
    return PROBLEMS[saved];
  }

  return (
    <FormDialog
      title={`${COMPANY_NAMES[company]} key`}
      note="Locked on this computer. Only its last four characters are shown again."
      action="Save and test"
      onSave={save}
      onClose={onClose}
    >
      <label className="grid gap-1.5 text-sm font-medium">
        Paste the key
        <input
          type="password"
          autoComplete="off"
          required
          className={CONTROL}
          value={key}
          onChange={(event) => {
            setKey(event.target.value);
          }}
        />
      </label>
    </FormDialog>
  );
}
