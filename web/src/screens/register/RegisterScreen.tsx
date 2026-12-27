import type { Account } from "../../api/client";
import { AccountLayout } from "../../shared/account/AccountLayout";
import { Heading } from "../../shared/account/Heading";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { RegisterForm } from "./RegisterForm";
import { useRegistration } from "./useRegistration";

interface Props {
  onSignedIn: (account: Account) => void;
  onSignIn: () => void;
}

/** The first run: creates the one account of this copy. */
export function RegisterScreen({ onSignedIn, onSignIn }: Props) {
  useDocumentTitle("Create your Sonder account");
  const registration = useRegistration(onSignedIn);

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
            This copy of Sonder is yours alone, so you do this once.
          </Heading>
          <RegisterForm registration={registration} />
        </>
      )}
    </AccountLayout>
  );
}
