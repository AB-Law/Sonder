import { lazy, Suspense, useEffect, useState } from "react";

import type { Account } from "./api/client";
import { AiSettingsScreen } from "./screens/ai-settings/AiSettingsScreen";
import { RebuildScreen } from "./screens/ai-settings/rebuild/RebuildScreen";
import { AssistantScreen } from "./screens/assistant/AssistantScreen";
import { BackToAnswer } from "./screens/assistant/BackToAnswer";
import { clearConversation } from "./screens/assistant/conversation";
import { InboxScreen } from "./screens/inbox/InboxScreen";
import { useAiSettingsRequested } from "./shared/aiSettingsAddress";
import { useAssistantRequested } from "./shared/assistantAddress";
import { useConflictAddress } from "./shared/conflictAddress";
import {
  useEverythingRequested,
  useExploreAddress,
} from "./shared/exploreAddress";
import { useHistoryAddress } from "./shared/historyAddress";
import { useInboxRequested } from "./shared/inboxAddress";
import { useRebuildRequested } from "./shared/rebuildAddress";
import { ReviewScreen } from "./screens/review/ReviewScreen";
import { useReviewRequested } from "./shared/reviewAddress";
// The daily page is styled like a note before the editor has arrived.
import "./screens/note/note.css";
import { OpeningScreen } from "./screens/opening/OpeningScreen";
import { PreferencesScreen } from "./screens/preferences/PreferencesScreen";
import { HomeScreen } from "./screens/home/HomeScreen";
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
import { keepUntilSaved } from "./shared/pendingSaves";
import { useSearchRequested, useSearchShortcut } from "./shared/searchAddress";
import {
  useSpaceGraphRequested,
  useSpaceRequested,
  useSpacesRequested,
  useTimelineRequested,
} from "./shared/spacesAddress";
import { SearchScreen } from "./screens/search/SearchScreen";
import { SpaceScreen } from "./screens/spaces/overview/SpaceScreen";
import { SpacesScreen } from "./screens/spaces/SpacesScreen";
import { TimelineScreen } from "./screens/spaces/timeline/TimelineScreen";
import { useDayAddress } from "./shared/todayAddress";
import { setOwner, unsentOf } from "./shared/unsentStore";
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

// The drawing library is large, so it is fetched when first needed.
const ExploreScreen = lazy(() =>
  import("./screens/explore/ExploreScreen").then((screen) => ({
    default: screen.ExploreScreen,
  })),
);

const EverythingScreen = lazy(() =>
  import("./screens/explore/everything/EverythingScreen").then((screen) => ({
    default: screen.EverythingScreen,
  })),
);

const SpaceGraphScreen = lazy(() =>
  import("./screens/spaces/graph/SpaceGraphScreen").then((screen) => ({
    default: screen.SpaceGraphScreen,
  })),
);

const ConflictPage = lazy(() =>
  import("./ConflictPage").then((page) => ({ default: page.ConflictPage })),
);

interface Props {
  account: Account;
  onSignedOut: () => void;
}

interface Preferred {
  state: PreferencesState;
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

/** A note's history or its two versions, if the address asks for one. */
function NotePast({ email }: { email: string }) {
  const history = useHistoryAddress();
  const conflict = useConflictAddress();
  if (conflict) {
    return <ConflictPage key={conflict} noteId={conflict} />;
  }
  return history ? (
    <HistoryPage key={history} noteId={history} email={email} />
  ) : null;
}

function Start({ account, onSignedOut, state }: Props & Preferred) {
  const saved = state.kind === "ready" ? state.preferences.time_zone : null;
  return (
    <HomeScreen
      email={account.email}
      timeZone={saved ?? computerTimeZone()}
      ready={state.kind !== "loading"}
      onSignedOut={onSignedOut}
    />
  );
}

/** A note, what it was before, or Home. */
function Writing({ account, onSignedOut, state }: Props & Preferred) {
  const note = useNoteAddress();
  const history = useHistoryAddress();
  const conflict = useConflictAddress();

  if (!note && !history && !conflict) {
    return <Start account={account} onSignedOut={onSignedOut} state={state} />;
  }
  return (
    <Suspense fallback={<OpeningScreen />}>
      {note ? (
        <>
          <BackToAnswer noteId={note.id} />
          <NoteScreen key={note.id} address={note} />
        </>
      ) : (
        <NotePast email={account.email} />
      )}
    </Suspense>
  );
}

/** Sends what this account wrote and the server has not had yet. */
function useUnsent(email: string) {
  // While rendering, so that no screen reads a note before this has begun.
  useState(() => {
    setOwner(email);
    if (unsentOf(email).length > 0) {
      const savers = import("./screens/note/savers");
      keepUntilSaved(savers.then(({ sendUnsent }) => sendUnsent()));
    }
  });
  useEffect(() => {
    setOwner(email);
    return () => {
      setOwner(null);
    };
  }, [email]);
}

/** One space or its timeline, the list of spaces, or null anywhere else. */
function useSpacesPlace() {
  const all = useSpacesRequested();
  const one = useSpaceRequested();
  const timeline = useTimelineRequested();
  if (timeline) {
    return <TimelineScreen key={timeline} id={timeline} />;
  }
  if (one) {
    return <SpaceScreen key={one} id={one} />;
  }
  return all ? <SpacesScreen /> : null;
}

/** The graph of a space, around one note or of everything, if asked for. */
function useGraphScreen() {
  const space = useSpaceGraphRequested();
  const explored = useExploreAddress();
  const everything = useEverythingRequested();
  if (space) {
    return <SpaceGraphScreen key={space} id={space} />;
  }
  if (explored) {
    return <ExploreScreen key={explored} noteId={explored} />;
  }
  return everything ? <EverythingScreen /> : null;
}

/** A graph, or null anywhere else. */
function useGraphPlace() {
  const graph = useGraphScreen();
  return graph && <Suspense fallback={<OpeningScreen />}>{graph}</Suspense>;
}

/** The screens of spaces and graphs, or null anywhere else. */
function useSpacesOrExplorePlace() {
  const spaces = useSpacesPlace();
  const graph = useGraphPlace();
  return spaces ?? graph;
}

/** A screen of Settings, or null anywhere else. */
function useSettingsPlace(preferences: ReturnType<typeof usePreferences>) {
  const general = usePreferencesRequested();
  const ai = useAiSettingsRequested();
  const rebuild = useRebuildRequested();
  if (rebuild) {
    return <RebuildScreen />;
  }
  if (general) {
    return <PreferencesScreen controls={preferences} />;
  }
  return ai ? <AiSettingsScreen /> : null;
}

/** The conversation is one account's: signing out clears it. */
function useForgetConversation() {
  useEffect(() => clearConversation, []);
}

/** Search or the assistant, or null anywhere else. */
function useAskingPlace() {
  const search = useSearchRequested();
  const assistant = useAssistantRequested();
  if (search) {
    return <SearchScreen />;
  }
  return assistant ? <AssistantScreen /> : null;
}

/** The screens of what waits for you, or null anywhere else. */
function useWaitingPlace() {
  const inbox = useInboxRequested();
  const review = useReviewRequested();
  if (inbox) {
    return <InboxScreen />;
  }
  return review ? <ReviewScreen /> : null;
}

/** Someone signed in: their theme, and the screen they ask for. */
export function Member({ account, onSignedOut }: Props) {
  useUnsent(account.email);
  useForgetConversation();
  const preferences = usePreferences();
  const settings = useSettingsPlace(preferences);
  const day = useDayAddress();
  const library = useLibraryPlace();
  const asking = useAskingPlace();
  const waiting = useWaitingPlace();
  const spaces = useSpacesOrExplorePlace();
  useSearchShortcut();
  const { state } = preferences;
  useTheme(state.kind === "ready" ? state.preferences.theme : "system");

  if (settings) {
    return settings;
  }
  if (asking) {
    return asking;
  }
  if (waiting) {
    return waiting;
  }
  if (spaces) {
    return spaces;
  }
  if (day) {
    return <Day asked={day} state={state} />;
  }
  if (library) {
    return <LibraryScreen place={library} />;
  }
  return <Writing account={account} onSignedOut={onSignedOut} state={state} />;
}
