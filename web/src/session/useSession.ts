import { useCallback, useEffect, useState } from "react";

import type { Account } from "../api/client";
import { clearAddress, goToSignIn } from "./address";
import { openSession, type Opening } from "./accountApi";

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
      setSession({ kind: "sign-in" });
    },
  };
}
