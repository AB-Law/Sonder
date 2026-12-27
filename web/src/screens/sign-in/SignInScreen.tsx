import { useState, type SyntheticEvent } from "react";

import type { Account } from "../../api/client";
import { signIn } from "../../session/accountApi";
import { FORGOTTEN_PASSWORD_ADDRESS } from "../../session/address";
import { AccountLayout } from "../../shared/account/AccountLayout";
import { Field } from "../../shared/account/Field";
import { Heading } from "../../shared/account/Heading";
import { PasswordField } from "../../shared/account/PasswordField";
import { Notice } from "../../shared/Notice";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { TextLink } from "./TextLink";

type Status = "editing" | "signing-in" | "wrong" | "unreachable";

const NOTICES = {
  wrong: "That email and password do not match. Check both, then try again.",
  unreachable:
    "Sonder is not answering. Check that it is running, then try again.",
};

export function SignInScreen({
  onSignedIn,
}: {
  onSignedIn: (account: Account) => void;
}) {
  useDocumentTitle("Sign in to Sonder");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [status, setStatus] = useState<Status>("editing");
  const busy = status === "signing-in";

  async function send() {
    setStatus("signing-in");
    const outcome = await signIn({ email, password });
    if (outcome.kind === "signed-in") {
      onSignedIn(outcome.account);
    } else {
      setStatus(outcome.kind);
    }
  }

  function submit(event: SyntheticEvent) {
    event.preventDefault();
    if (!busy) {
      void send();
    }
  }

  return (
    <AccountLayout>
      <Heading title="Welcome back">Today’s page is waiting.</Heading>
      {(status === "wrong" || status === "unreachable") && (
        <Notice>{NOTICES[status]}</Notice>
      )}
      <form noValidate onSubmit={submit} className="grid gap-4.5">
        <Field
          label="Email"
          name="email"
          type="email"
          autoComplete="username"
          value={email}
          onChange={setEmail}
        />
        <PasswordField
          autoComplete="current-password"
          value={password}
          onChange={setPassword}
        />
        <PrimaryButton busy={busy}>
          {busy ? "Signing in…" : "Sign in"}
        </PrimaryButton>
      </form>
      <TextLink
        href={FORGOTTEN_PASSWORD_ADDRESS}
        label="Forgot your password?"
      />
    </AccountLayout>
  );
}
