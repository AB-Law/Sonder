import { AiSettingsScreen } from "./screens/ai-settings/AiSettingsScreen";
import { RebuildScreen } from "./screens/ai-settings/rebuild/RebuildScreen";
import { PreferencesScreen } from "./screens/preferences/PreferencesScreen";
import { usePreferencesRequested } from "./session/address";
import type { usePreferences } from "./session/usePreferences";
import { useAiSettingsRequested } from "./shared/aiSettingsAddress";
import { useRebuildRequested } from "./shared/rebuildAddress";

/** A screen of Settings, or null anywhere else. */
export function useSettingsPlace(
  preferences: ReturnType<typeof usePreferences>,
  onSignedOut: () => void,
) {
  const general = usePreferencesRequested();
  const ai = useAiSettingsRequested();
  const rebuild = useRebuildRequested();
  if (rebuild) {
    return <RebuildScreen />;
  }
  if (general) {
    return (
      <PreferencesScreen controls={preferences} onSignedOut={onSignedOut} />
    );
  }
  return ai ? <AiSettingsScreen /> : null;
}
