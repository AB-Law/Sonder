import { useCallback, useEffect, useState } from "react";

import type { Preferences } from "../api/client";
import { openPreferences, savePreferences } from "./preferencesApi";

export type PreferencesState =
  | { kind: "loading" }
  | { kind: "failed" }
  | { kind: "ready"; preferences: Preferences };

export interface PreferencesControls {
  state: PreferencesState;
  retry: () => void;
  /** Says whether the choice was stored. */
  save: (chosen: Preferences) => Promise<boolean>;
}

export function usePreferences(): PreferencesControls {
  const [state, setState] = useState<PreferencesState>({ kind: "loading" });

  const load = useCallback(() => {
    void openPreferences().then((preferences) => {
      setState(
        preferences ? { kind: "ready", preferences } : { kind: "failed" },
      );
    });
  }, []);
  useEffect(load, [load]);

  return {
    state,
    retry: () => {
      setState({ kind: "loading" });
      load();
    },
    save: async (chosen) => {
      const preferences = await savePreferences(chosen);
      if (preferences) {
        setState({ kind: "ready", preferences });
      }
      return preferences !== undefined;
    },
  };
}
