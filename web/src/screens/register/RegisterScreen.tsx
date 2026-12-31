import type { Account } from "../../api/client";
import { PRIVACY_ADDRESS, SIGN_IN_ADDRESS } from "../../session/address";
import { AccountLayout } from "../../shared/account/AccountLayout";
import { Heading } from "../../shared/account/Heading";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { RegisterForm } from "./RegisterForm";
import { TextLink } from "../../shared/account/TextLink";
import { useRegistration } from "./useRegistration";

interface Props {
  onSignedIn: (account: Account) => void;
  onSignIn: () => void;
  /** A hosted server, which takes invited people. */
  invitationNeeded?: boolean;
}

const OWN_COPY = "This copy of Sonder is yours alone, so you do this once.";
const HOSTED =
  "You need an invitation to join. Whoever runs this server can read what you store on it.";

/** Creates the one account of your own copy, or yours on a hosted server. */
export function RegisterScreen(props: Props) {
  const { onSignedIn, onSignIn, invitationNeeded = false } = props;
  useDocumentTitle("Create your Sonder account");
  const registration = useRegistration(onSignedIn, invitationNeeded);

  return (
    <AccountLayout>
      {registration.status === "closed" ? (
        <>
          <Heading title="This copy has an owner">
            Each copy of Sonder holds one account, and this one is already set
            up.
          </Heading>
          <PrimaryButton onClick={onSignIn}>Sign in</PrimaryButton>
        </>
      ) : (
        <>
          <Heading title="Create your account">
            {invitationNeeded ? HOSTED : OWN_COPY}
          </Heading>
          {/* A new tab, so the invitation and what is typed stay here. */}
          {invitationNeeded && (
            <TextLink
              href={PRIVACY_ADDRESS}
              label="Privacy: what is stored (new tab)"
              newTab
            />
          )}
          <RegisterForm registration={registration} />
          {invitationNeeded && (
            <TextLink
              href={SIGN_IN_ADDRESS}
              label="I already have an account"
            />
          )}
        </>
      )}
    </AccountLayout>
  );
}
