import type { Account } from "./api/client";
import { Member } from "./Member";
import { Shell } from "./menu/Shell";
import { Capture } from "./screens/capture/Capture";
import { FrontPageScreen } from "./screens/front-page/FrontPageScreen";
import { OpeningScreen } from "./screens/opening/OpeningScreen";
import { RegisterScreen } from "./screens/register/RegisterScreen";
import { ForgottenPasswordScreen } from "./screens/sign-in/ForgottenPasswordScreen";
import { SignInScreen } from "./screens/sign-in/SignInScreen";
import {
  useAccountRequested,
  usePasswordHelpRequested,
} from "./session/address";
import { useSession } from "./session/useSession";

interface VisitorProps {
  hasAccount: boolean;
  onSignedIn: (account: Account) => void;
  onSignIn: () => void;
}

/** Someone not signed in: the front page, then the form they ask for. */
function Visitor({ hasAccount, onSignedIn, onSignIn }: VisitorProps) {
  const formRequested = useAccountRequested();
  const passwordHelpRequested = usePasswordHelpRequested();

  if (!formRequested) {
    return <FrontPageScreen hasAccount={hasAccount} />;
  }
  if (!hasAccount) {
    return <RegisterScreen onSignedIn={onSignedIn} onSignIn={onSignIn} />;
  }
  return passwordHelpRequested ? (
    <ForgottenPasswordScreen />
  ) : (
    <SignInScreen onSignedIn={onSignedIn} />
  );
}

/** Picks the screen for who is at the browser. */
export function App() {
  const { session, retry, signedIn, showSignIn } = useSession();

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
      return (
        <Capture>
          {(capture) => (
            <Shell capture={capture}>
              <Member account={session.account} onSignedOut={showSignIn} />
            </Shell>
          )}
        </Capture>
      );
  }
}
