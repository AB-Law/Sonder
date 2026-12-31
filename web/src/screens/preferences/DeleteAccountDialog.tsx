/** Asks for the password, then deletes the account and leaves. */
import { useState } from "react";

import { CONTROL } from "../../shared/controlStyles";
import { FormDialog } from "../../shared/FormDialog";
import { currentOwner, forgetUnsentOf } from "../../shared/unsentStore";
import { useLoad } from "../../shared/useLoad";
import { deleteAccount, deletionNotice } from "./deletionApi";

const REFUSED = {
  wrong: "That is not your password. Nothing was deleted.",
  "too-many": "Too many wrong tries. Wait 15 minutes, then try again.",
  unanswered: "Not deleted, because Sonder did not answer. Try again.",
};

function keptFor(days: number | null): string {
  return days === null
    ? "Backup files you made yourself still hold it until you delete them."
    : `The server's backups still hold it for up to ${String(days)} days.`;
}

export function DeleteAccountDialog({ onClose }: { onClose: () => void }) {
  const [password, setPassword] = useState("");
  const { state } = useLoad(deletionNotice);

  async function remove(): Promise<string> {
    const email = currentOwner();
    const outcome = await deleteAccount(password);
    if (outcome !== "deleted") {
      return REFUSED[outcome];
    }
    forgetUnsentOf(email);
    // Opened again from the start, so nothing of the account stays on screen.
    window.location.assign("/");
    return "";
  }

  return (
    <FormDialog
      title="Delete your account?"
      note={
        state.kind === "ready"
          ? keptFor(state.value.backup_days)
          : "There is no undo."
      }
      action="Delete my account"
      warning
      onSave={remove}
      onClose={onClose}
    >
      <p>
        Every note, journal page, picture and saved key is deleted. There is no
        undo. Download your data first if you want to keep it.
      </p>
      <label className="grid gap-1 text-sm font-medium">
        <span>Your password</span>
        <input
          type="password"
          autoComplete="current-password"
          required
          className={CONTROL}
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
          }}
        />
      </label>
    </FormDialog>
  );
}
