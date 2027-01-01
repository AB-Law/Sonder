import { useCallback, useEffect, useState } from "react";

import { savesDone } from "../../shared/pendingSaves";
import { openPage, type Opened } from "./dayApi";

export type DayState = Opened | { kind: "loading" };

interface Loaded {
  asked: string;
  state: DayState;
}

/**
 * The page of the day asked for. Only the newest request is shown, and none is
 * made for a day ahead, which has no page yet.
 */
export function useDay(asked: string, ahead: boolean) {
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (ahead) {
      return;
    }
    let wanted = true;
    void savesDone()
      .then(() => openPage(asked))
      .then((state) => {
        if (wanted) {
          setLoaded({ asked, state });
        }
      });
    return () => {
      wanted = false;
    };
  }, [asked, ahead, attempt]);

  const retry = useCallback(() => {
    setLoaded(null);
    setAttempt((count) => count + 1);
  }, []);
  const state: DayState =
    loaded?.asked === asked ? loaded.state : { kind: "loading" };
  return { state, retry };
}
