import { lazy, Suspense } from "react";

import type { Account } from "./api/client";
import { OpeningScreen } from "./screens/opening/OpeningScreen";
import { PreferencesScreen } from "./screens/preferences/PreferencesScreen";
import { SignedInScreen } from "./screens/signed-in/SignedInScreen";
import { usePreferencesRequested } from "./session/address";
import { usePreferences } from "./session/usePreferences";
import { LibraryScreen } from "./screens/library/LibraryScreen";
import { useLibraryPlace } from "./shared/libraryAddress";
import { useNoteAddress } from "./shared/noteAddress";
import { useSearchRequested, useSearchShortcut } from "./shared/searchAddress";
import { SearchScreen } from "./screens/search/SearchScreen";
import { useTheme } from "./theme/useTheme";

// The editor is the largest part of the app, so it is fetched when first needed.
const NoteScreen = lazy(() =>
  import("./screens/note/NoteScreen").then((screen) => ({
    default: screen.NoteScreen,
  })),
);

interface Props {
  account: Account;
  onSignedOut: () => void;
}

/** Someone signed in: their theme, and the screen they ask for. */
export function Member({ account, onSignedOut }: Props) {
  const preferences = usePreferences();
  const asked = usePreferencesRequested();
  const note = useNoteAddress();
  const library = useLibraryPlace();
  const search = useSearchRequested();
  useSearchShortcut();
  const { state } = preferences;
  useTheme(state.kind === "ready" ? state.preferences.theme : "system");

  if (asked) {
    return <PreferencesScreen controls={preferences} />;
  }
  if (search) {
    return <SearchScreen />;
  }
  if (library) {
    return <LibraryScreen place={library} />;
  }
  return note ? (
    <Suspense fallback={<OpeningScreen />}>
      <NoteScreen key={note.id} address={note} />
    </Suspense>
  ) : (
    <SignedInScreen account={account} onSignedOut={onSignedOut} />
  );
}
