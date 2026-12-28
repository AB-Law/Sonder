/** The line under a daily page's date: who may read it. */
import { useCallback, useEffect } from "react";

import type { PrivacyLevel } from "../../api/client";
import { useLoad } from "../../shared/useLoad";
import { readPrivacy } from "./privacyApi";
import { onPrivacy } from "./privacyChanges";

const LINES: Record<PrivacyLevel, string> = {
  cloud_allowed: "A cloud AI may read this",
  local_only: "No cloud AI reads this",
  no_ai: "No AI reads this",
};

/** Says nothing until the server has answered, rather than guess. */
export function DayAbout({ noteId }: { noteId: string }) {
  const load = useCallback(() => readPrivacy(noteId), [noteId]);
  const { state, replace } = useLoad(load);
  useEffect(() => onPrivacy(noteId, replace), [noteId, replace]);
  return state.kind === "ready" ? LINES[state.value.level] : null;
}
