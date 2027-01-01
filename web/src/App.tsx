import type { Account } from "./api/client";
import { Member } from "./Member";
import { Shell } from "./menu/Shell";
import { Capture } from "./screens/capture/Capture";
import { FrontPageScreen } from "./screens/front-page/FrontPageScreen";
import { OpeningScreen } from "./screens/opening/OpeningScreen";
import { PrivacyScreen } from "./screens/privacy/PrivacyScreen";
import { SearchBox } from "./screens/search/SearchBox";
import { RegisterScreen } from "./screens/register/RegisterScreen";
import { ForgottenPasswordScreen } from "./screens/sign-in/ForgottenPasswordScreen";
import { SignInScreen } from "./screens/sign-in/SignInScreen";
import {
  useAccountRequested,
  useJoinRequested,
  usePasswordHelpRequested,
  usePrivacyRequested,
} from "./session/address";
import { useSession } from "./session/useSession";

interface VisitorProps {
  hasAccount: boolean;
  invitationNeeded: boolean;
  onSignedIn: (account: Account) => void;
  onSignIn: () => void;
}

/** Someone not signed in: the front page, then the form they ask for. */
function Visitor(props: VisitorProps) {
  const { hasAccount, invitationNeeded, onSignedIn, onSignIn } = props;
  const formRequested = useAccountRequested();
  const joinRequested = useJoinRequested();
  const passwordHelpRequested = usePasswordHelpRequested();

  if (!formRequested) {
    return <FrontPageScreen hasAccount={hasAccount} />;
  }
  // A hosted server takes new people after its first account too.
  if (!hasAccount || (invitationNeeded && joinRequested)) {
    return (
      <RegisterScreen
        invitationNeeded={invitationNeeded}
        onSignedIn={onSignedIn}
        onSignIn={onSignIn}
      />
    );
  }
  return passwordHelpRequested ? (
    <ForgottenPasswordScreen />
  ) : (
    <SignInScreen invitationNeeded={invitationNeeded} onSignedIn={onSignedIn} />
  );
}

/** Picks the screen for who is at the browser. */
export function App() {
  const { session, retry, signedIn, showSignIn } = useSession();
  const privacyRequested = usePrivacyRequested();

  // Read before signing up, so it does not wait to learn who is here.
  if (privacyRequested) {
    return <PrivacyScreen />;
  }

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
          invitationNeeded={session.invitationNeeded}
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
              <SearchBox />
            </Shell>
          )}
        </Capture>
      );
  }
}
