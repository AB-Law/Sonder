import { useState, type SyntheticEvent } from "react";

import type { Preferences } from "../../api/client";
import { computerTimeZone } from "../../session/preferencesApi";
import { Notice } from "../../shared/Notice";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { ThemeChoice } from "./ThemeChoice";
import { TimeZoneField } from "./TimeZoneField";

interface Props {
  saved: Preferences;
  onSave: (chosen: Preferences) => Promise<boolean>;
}

type Progress = "editing" | "saving" | "saved" | "failed";

export function PreferencesForm({ saved, onSave }: Props) {
  const [theme, setTheme] = useState(saved.theme);
  const [timeZone, setTimeZone] = useState(
    saved.time_zone ?? computerTimeZone(),
  );
  const [progress, setProgress] = useState<Progress>("editing");

  function change<T>(set: (value: T) => void) {
    return (value: T) => {
      set(value);
      setProgress("editing");
    };
  }

  async function submit(event: SyntheticEvent) {
    event.preventDefault();
    if (progress === "saving") {
      return;
    }
    setProgress("saving");
    const stored = await onSave({ theme, time_zone: timeZone });
    setProgress(stored ? "saved" : "failed");
  }

  return (
    <form className="grid gap-6" onSubmit={(event) => void submit(event)}>
      <ThemeChoice value={theme} onChange={change(setTheme)} />
      <TimeZoneField
        value={timeZone}
        onChange={change(setTimeZone)}
        unsaved={saved.time_zone === null}
      />
      {progress === "failed" && (
        <Notice>Not saved, because Sonder did not answer. Try again.</Notice>
      )}
      <PrimaryButton busy={progress === "saving"}>
        {progress === "saving" ? "Saving…" : "Save"}
      </PrimaryButton>
      <p role="status" className="min-h-6 text-center text-quiet">
        {progress === "saved" ? "Saved." : ""}
      </p>
    </form>
  );
}
