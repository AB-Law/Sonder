import { lazy, Suspense } from "react";

import { OpeningScreen } from "./screens/opening/OpeningScreen";
import { RegisterScreen } from "./screens/register/RegisterScreen";
import { SignInScreen } from "./screens/sign-in/SignInScreen";
import { SignedInScreen } from "./screens/signed-in/SignedInScreen";
import { useSession } from "./session/useSession";
import { useNoteAddress } from "./shared/noteAddress";

// The editor is the largest part of the app, so it is fetched when first needed.
const NoteScreen = lazy(() =>
  import("./screens/note/NoteScreen").then((screen) => ({
    default: screen.NoteScreen,
  })),
);

/** Picks the screen for who is at the browser. */
export function App() {
  const { session, retry, signedIn, showSignIn } = useSession();
  const note = useNoteAddress();

  switch (session.kind) {
    case "loading":
      return <OpeningScreen />;
    case "unreachable":
      return <OpeningScreen onRetry={retry} />;
    case "register":
      return <RegisterScreen onSignedIn={signedIn} onSignIn={showSignIn} />;
    case "sign-in":
      return <SignInScreen onSignedIn={signedIn} />;
    case "signed-in":
      return note ? (
        <Suspense fallback={<OpeningScreen />}>
          <NoteScreen key={note.id} address={note} />
        </Suspense>
      ) : (
        <SignedInScreen account={session.account} onSignedOut={showSignIn} />
      );
  }
}
