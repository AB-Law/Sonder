import { useState } from "react";

import type { Account } from "../../api/client";
import { signOut } from "../../session/accountApi";
import { PREFERENCES_ADDRESS } from "../../session/address";
import { Notice } from "../../shared/Notice";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { useDocumentTitle } from "../../shared/useDocumentTitle";

interface Props {
  account: Account;
  onSignedOut: () => void;
}

/** A placeholder until the daily page replaces it. */
export function SignedInScreen({ account, onSignedOut }: Props) {
  useDocumentTitle("Sonder");
  const [leaving, setLeaving] = useState(false);
  const [failed, setFailed] = useState(false);

  async function leave() {
    if (leaving) {
      return;
    }
    setLeaving(true);
    setFailed(false);
    if (await signOut()) {
      onSignedOut();
    } else {
      setLeaving(false);
      setFailed(true);
    }
  }

  return (
    <main className="grid min-h-dvh place-content-center justify-items-center gap-4 p-6 text-center">
      <h1 className="font-display text-4xl text-accent">Sonder</h1>
      <p className="text-quiet">
        Signed in as {account.name}. Writing comes next.
      </p>
      {failed && (
        <Notice>You are still signed in, because Sonder did not answer.</Notice>
      )}
      <PrimaryButton busy={leaving} onClick={() => void leave()}>
        {leaving ? "Signing out…" : "Sign out"}
      </PrimaryButton>
      <a
        href={PREFERENCES_ADDRESS}
        className="flex min-h-11 items-center text-accent underline"
      >
        Preferences
      </a>
    </main>
  );
}
