import { OpeningScreen } from "./screens/opening/OpeningScreen";
import { RegisterScreen } from "./screens/register/RegisterScreen";
import { SignInScreen } from "./screens/sign-in/SignInScreen";
import { SignedInScreen } from "./screens/signed-in/SignedInScreen";
import { useSession } from "./session/useSession";

/** Picks the screen for who is at the browser. */
export function App() {
  const { session, retry, signedIn, showSignIn } = useSession();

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
      return (
        <SignedInScreen account={session.account} onSignedOut={showSignIn} />
      );
  }
}
