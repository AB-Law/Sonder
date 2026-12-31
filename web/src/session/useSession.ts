import { useCallback, useEffect, useState } from "react";

import type { Account } from "../api/client";
import { clearAddress, goToSignIn } from "./address";
import { isInvitationNeeded, openSession, type Opening } from "./accountApi";

/** How often the app is asked again while it does not answer. */
const ASK_AGAIN_MS = 3000;

export type Session = Opening | { kind: "loading" };

export interface SessionControls {
  session: Session;
  /** Asks the app again, after it did not answer. */
  retry: () => void;
  signedIn: (account: Account) => void;
  /** Shows the sign-in screen, after signing out or finding an account exists. */
  showSignIn: () => void;
}

export function useSession(): SessionControls {
  const [session, setSession] = useState<Session>({ kind: "loading" });

  const load = useCallback(() => {
    void openSession().then(setSession);
  }, []);
  useEffect(load, [load]);
  // What was written offline is sent once the app answers, without a click.
  useEffect(() => {
    if (session.kind !== "unreachable") {
      return undefined;
    }
    const timer = window.setTimeout(load, ASK_AGAIN_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [session, load]);

  return {
    session,
    retry: () => {
      setSession({ kind: "loading" });
      load();
    },
    signedIn: (account) => {
      clearAddress();
      setSession({ kind: "signed-in", account });
    },
    showSignIn: () => {
      goToSignIn();
      setSession({ kind: "sign-in", invitationNeeded: false });
      void isInvitationNeeded().then((invitationNeeded) => {
        setSession((now) =>
          now.kind === "sign-in" ? { ...now, invitationNeeded } : now,
        );
      });
    },
  };
}
