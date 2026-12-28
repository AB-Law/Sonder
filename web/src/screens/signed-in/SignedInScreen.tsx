import { useState } from "react";

import type { Account } from "../../api/client";
import { signOut } from "../../session/accountApi";
import { PREFERENCES_ADDRESS } from "../../session/address";
import { INBOX_ADDRESS } from "../../shared/inboxAddress";
import { lastNote } from "../../shared/lastNote";
import { LIBRARY_ADDRESS } from "../../shared/libraryAddress";
import { openNewNote, openNote } from "../../shared/noteAddress";
import { Notice } from "../../shared/Notice";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { SEARCH_ADDRESS } from "../../shared/searchAddress";
import { openToday } from "../../shared/todayAddress";
import { useDocumentTitle } from "../../shared/useDocumentTitle";

const PLACES = [
  ["Inbox", INBOX_ADDRESS],
  ["Search", SEARCH_ADDRESS],
  ["Library", LIBRARY_ADDRESS],
  ["Preferences", PREFERENCES_ADDRESS],
] as const;

interface Props {
  account: Account;
  onSignedOut: () => void;
}

/** The ways into writing, until the side menu replaces this screen. */
export function SignedInScreen({ account, onSignedOut }: Props) {
  useDocumentTitle("Sonder");
  const [leaving, setLeaving] = useState(false);
  const [failed, setFailed] = useState(false);
  const last = lastNote();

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
      <p className="text-quiet">Signed in as {account.name}.</p>
      <PrimaryButton onClick={openToday}>Today</PrimaryButton>
      <PrimaryButton onClick={openNewNote}>New note</PrimaryButton>
      {last && (
        <button
          type="button"
          className="text-accent underline underline-offset-4"
          onClick={() => {
            openNote(last);
          }}
        >
          Continue your last note
        </button>
      )}
      {failed && (
        <Notice>You are still signed in, because Sonder did not answer.</Notice>
      )}
      <PrimaryButton busy={leaving} onClick={() => void leave()}>
        {leaving ? "Signing out…" : "Sign out"}
      </PrimaryButton>
      {PLACES.map(([name, address]) => (
        <a
          key={name}
          href={address}
          className="flex min-h-11 items-center text-accent underline"
        >
          {name}
        </a>
      ))}
    </main>
  );
}
