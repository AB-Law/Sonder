import { lazy, Suspense } from "react";

import type { Account } from "./api/client";
import { FrontPageScreen } from "./screens/front-page/FrontPageScreen";
import { OpeningScreen } from "./screens/opening/OpeningScreen";
import { RegisterScreen } from "./screens/register/RegisterScreen";
import { SignInScreen } from "./screens/sign-in/SignInScreen";
import { SignedInScreen } from "./screens/signed-in/SignedInScreen";
import { useAccountRequested } from "./session/address";
import { useSession } from "./session/useSession";
import { useNoteAddress } from "./shared/noteAddress";

// The editor is the largest part of the app, so it is fetched when first needed.
const NoteScreen = lazy(() =>
  import("./screens/note/NoteScreen").then((screen) => ({
    default: screen.NoteScreen,
  })),
);

interface VisitorProps {
  hasAccount: boolean;
  onSignedIn: (account: Account) => void;
  onSignIn: () => void;
}

/** Someone not signed in: the front page, then the form they ask for. */
function Visitor({ hasAccount, onSignedIn, onSignIn }: VisitorProps) {
  const formRequested = useAccountRequested();

  if (!formRequested) {
    return <FrontPageScreen hasAccount={hasAccount} />;
  }
  return hasAccount ? (
    <SignInScreen onSignedIn={onSignedIn} />
  ) : (
    <RegisterScreen onSignedIn={onSignedIn} onSignIn={onSignIn} />
  );
}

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
    case "sign-in":
      return (
        <Visitor
          hasAccount={session.kind === "sign-in"}
          onSignedIn={signedIn}
          onSignIn={showSignIn}
        />
      );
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
