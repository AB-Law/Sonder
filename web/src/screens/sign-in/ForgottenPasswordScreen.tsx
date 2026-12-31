import { SIGN_IN_ADDRESS } from "../../session/address";
import { AccountLayout } from "../../shared/account/AccountLayout";
import { Heading } from "../../shared/account/Heading";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { TextLink } from "../../shared/account/TextLink";

const COMMAND =
  "docker compose run --rm api python -m sonder.cli.reset_password";

/** How to set a new password. The app itself cannot: only the computer can. */
export function ForgottenPasswordScreen() {
  useDocumentTitle("Forgotten password, Sonder");

  return (
    <AccountLayout>
      <Heading title="Forgot your password?">
        Sonder sends no email. You set a new one on the computer that runs it,
        and your notes stay as they are.
      </Heading>
      <ol className="grid list-decimal gap-3 pl-5">
        <li>On that computer, open a terminal in the Sonder folder.</li>
        <li>
          Run this command:
          <code className="mt-2 block rounded-[10px] border border-line bg-panel px-3.5 py-3 text-sm break-words select-all">
            {COMMAND}
          </code>
        </li>
        <li>
          Type the new password twice. Nothing shows as you type, and every
          browser is signed out.
        </li>
      </ol>
      <TextLink href={SIGN_IN_ADDRESS} label="Back to sign in" />
    </AccountLayout>
  );
}
