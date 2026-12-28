import { lazy, Suspense } from "react";

import type { Account } from "./api/client";
import { InboxScreen } from "./screens/inbox/InboxScreen";
import { useHistoryAddress } from "./shared/historyAddress";
import { useInboxRequested } from "./shared/inboxAddress";
// The daily page is styled like a note before the editor has arrived.
import "./screens/note/note.css";
import { OpeningScreen } from "./screens/opening/OpeningScreen";
import { PreferencesScreen } from "./screens/preferences/PreferencesScreen";
import { SignedInScreen } from "./screens/signed-in/SignedInScreen";
import { TodayScreen } from "./screens/today/TodayScreen";
import { usePreferencesRequested } from "./session/address";
import { computerTimeZone } from "./session/preferencesApi";
import {
  usePreferences,
  type PreferencesState,
} from "./session/usePreferences";
import { LibraryScreen } from "./screens/library/LibraryScreen";
import { useLibraryPlace } from "./shared/libraryAddress";
import { useNoteAddress } from "./shared/noteAddress";
import { useSearchRequested, useSearchShortcut } from "./shared/searchAddress";
import { SearchScreen } from "./screens/search/SearchScreen";
import { useDayAddress } from "./shared/todayAddress";
import { useTheme } from "./theme/useTheme";

const DayEditor = lazy(() =>
  import("./screens/note/DayEditor").then((editor) => ({
    default: editor.DayEditor,
  })),
);

// The editor is the largest part of the app, so it is fetched when first needed.
const NoteScreen = lazy(() =>
  import("./screens/note/NoteScreen").then((screen) => ({
    default: screen.NoteScreen,
  })),
);

// It shows text as the editor does, so it is fetched with it.
const HistoryPage = lazy(() =>
  import("./HistoryPage").then((page) => ({ default: page.HistoryPage })),
);

interface Props {
  account: Account;
  onSignedOut: () => void;
}

/**
 * The daily page waits for the preferences, because the first time they save
 * the time zone that says which day it is.
 */
function Day({ asked, state }: { asked: string; state: PreferencesState }) {
  if (state.kind === "loading") {
    return <OpeningScreen />;
  }
  const saved = state.kind === "ready" ? state.preferences.time_zone : null;
  return (
    <TodayScreen
      asked={asked}
      timeZone={saved ?? computerTimeZone()}
      Editor={DayEditor}
    />
  );
}

/** A note, its history, or the start screen. */
function Writing({ account, onSignedOut }: Props) {
  const note = useNoteAddress();
  const history = useHistoryAddress();

  if (!note && !history) {
    return <SignedInScreen account={account} onSignedOut={onSignedOut} />;
  }
  return (
    <Suspense fallback={<OpeningScreen />}>
      {note ? (
        <NoteScreen key={note.id} address={note} />
      ) : (
        history && <HistoryPage key={history} noteId={history} />
      )}
    </Suspense>
  );
}

/** Someone signed in: their theme, and the screen they ask for. */
export function Member({ account, onSignedOut }: Props) {
  const preferences = usePreferences();
  const asked = usePreferencesRequested();
  const day = useDayAddress();
  const library = useLibraryPlace();
  const search = useSearchRequested();
  const inbox = useInboxRequested();
  useSearchShortcut();
  const { state } = preferences;
  useTheme(state.kind === "ready" ? state.preferences.theme : "system");

  if (asked) {
    return <PreferencesScreen controls={preferences} />;
  }
  if (search) {
    return <SearchScreen />;
  }
  if (inbox) {
    return <InboxScreen />;
  }
  if (day) {
    return <Day asked={day} state={state} />;
  }
  if (library) {
    return <LibraryScreen place={library} />;
  }
  return <Writing account={account} onSignedOut={onSignedOut} />;
}
