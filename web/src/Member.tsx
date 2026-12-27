import type { Account } from "./api/client";
import { PreferencesScreen } from "./screens/preferences/PreferencesScreen";
import { SignedInScreen } from "./screens/signed-in/SignedInScreen";
import { usePreferencesRequested } from "./session/address";
import { usePreferences } from "./session/usePreferences";
import { useTheme } from "./theme/useTheme";

interface Props {
  account: Account;
  onSignedOut: () => void;
}

/** Someone signed in: their theme, and the screen they ask for. */
export function Member({ account, onSignedOut }: Props) {
  const preferences = usePreferences();
  const asked = usePreferencesRequested();
  const { state } = preferences;
  useTheme(state.kind === "ready" ? state.preferences.theme : "system");

  return asked ? (
    <PreferencesScreen controls={preferences} />
  ) : (
    <SignedInScreen account={account} onSignedOut={onSignedOut} />
  );
}
