/** The preference calls. Nothing comes back when the app did not do as asked. */
import {
  preferencesChange,
  preferencesCurrent,
  type Preferences,
} from "../api/client";

export function computerTimeZone(): string {
  return Intl.DateTimeFormat().resolvedOptions().timeZone;
}

export async function savePreferences(
  body: Preferences,
): Promise<Preferences | undefined> {
  const { data } = await preferencesChange({ body });
  return data;
}

/** The first time, the account takes this computer's time zone. */
export async function openPreferences(): Promise<Preferences | undefined> {
  const { data } = await preferencesCurrent();
  if (data?.time_zone !== null) {
    return data;
  }
  const filled = { ...data, time_zone: computerTimeZone() };
  return (await savePreferences(filled)) ?? data;
}
