/** "Sign out", at the foot of Settings. */
import { useState } from "react";

import { signOut } from "../../session/accountApi";
import { BUTTON } from "../../shared/controlStyles";
import { Notice } from "../../shared/Notice";

export function SignOut({ onSignedOut }: { onSignedOut: () => void }) {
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
    <div className="grid justify-items-start gap-3 border-t border-line pt-6">
      {failed && (
        <Notice>You are still signed in, because Sonder did not answer.</Notice>
      )}
      <button
        type="button"
        className={BUTTON}
        aria-disabled={leaving}
        onClick={() => void leave()}
      >
        {leaving ? "Signing out…" : "Sign out"}
      </button>
    </div>
  );
}
