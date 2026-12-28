/** Who may read one note, and changing it. */
import { useCallback, useState } from "react";

import type { PrivacyDetail, PrivacyLevel } from "../../api/client";
import { useLoad } from "../../shared/useLoad";
import { choosePrivacy, readPrivacy } from "./privacyApi";
import { tellPrivacy } from "./privacyChanges";
import { settingFor } from "./privacyWords";

export function usePrivacy(noteId: string) {
  const load = useCallback(() => readPrivacy(noteId), [noteId]);
  const { state, retry, replace } = useLoad(load);
  const [saved, setSaved] = useState("");

  /** Answers what went wrong, or "" once the level is stored. */
  async function choose(current: PrivacyDetail, level: PrivacyLevel) {
    setSaved("");
    const setting = settingFor(level, current.place);
    const stored = await choosePrivacy(noteId, setting);
    if (!stored) {
      return "That was not saved. Try again.";
    }
    replace(stored);
    tellPrivacy(noteId, stored);
    setSaved("Saved");
    return "";
  }

  return { state, retry, saved, choose };
}
