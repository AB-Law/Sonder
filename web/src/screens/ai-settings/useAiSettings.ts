/** What the screen shows, and what it says after a change. */
import { useCallback, useState } from "react";

import { useLoad } from "../../shared/useLoad";
import { readEverything } from "./aiSettingsApi";

export const NOT_DONE = "That did not work. Sonder is not answering.";

export function useAiSettings() {
  const { state, retry, replace } = useLoad(readEverything);
  const [said, setSaid] = useState("");

  // Reads again without the loading state, so the screen does not blink.
  const refresh = useCallback(async () => {
    const found = await readEverything();
    if (found) {
      replace(found);
    }
    return found;
  }, [replace]);

  /** Makes one change, shows its effect and says what happened. */
  const change = useCallback(
    async (done: Promise<boolean>, success: string) => {
      setSaid("");
      const worked = await done;
      if (worked) {
        await refresh();
      }
      setSaid(worked ? success : NOT_DONE);
      return worked;
    },
    [refresh],
  );

  return { state, retry, refresh, said, change };
}

export type Change = ReturnType<typeof useAiSettings>["change"];
