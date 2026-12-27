import { useEffect, useState, type RefObject } from "react";

import { LAST_STAGE } from "./notes";

const STEP_MS = 1800;

interface View {
  stage: number;
  chosen: number | null;
  /** Waiting to be seen, playing the year, or finished or taken over. */
  growth: "waiting" | "growing" | "done";
  paused: boolean;
}

export interface Growth extends View {
  showStage: (stage: number) => void;
  toggleNote: (note: number) => void;
  togglePause: () => void;
}

const START: View = {
  stage: LAST_STAGE,
  chosen: null,
  growth: "waiting",
  paused: false,
};

/**
 * Plays day one to a year, once, when the web first comes into view, unless the
 * computer asks for less motion.
 */
export function useGrowth(
  web: RefObject<HTMLElement | null>,
  still: boolean,
): Growth {
  const [view, setView] = useState(START);
  const waiting = view.growth === "waiting";
  const growing = view.growth === "growing" && view.stage < LAST_STAGE;

  useEffect(() => {
    if (still || !waiting || web.current === null) {
      return undefined;
    }
    const watcher = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          setView({ ...START, stage: 0, growth: "growing" });
        }
      },
      { threshold: 0.4 },
    );
    watcher.observe(web.current);
    return () => {
      watcher.disconnect();
    };
  }, [web, still, waiting]);

  useEffect(() => {
    if (!growing) {
      return undefined;
    }
    const timer = setTimeout(() => {
      setView((now) => ({ ...now, stage: now.stage + 1, chosen: null }));
    }, STEP_MS);
    return () => {
      clearTimeout(timer);
    };
  }, [growing, view.stage]);

  return {
    ...view,
    showStage: (stage) => {
      setView((now) => ({ ...now, stage, chosen: null, growth: "done" }));
    },
    toggleNote: (note) => {
      setView((now) => ({
        ...now,
        chosen: now.chosen === note ? null : note,
        growth: "done",
      }));
    },
    togglePause: () => {
      setView((now) => ({
        ...now,
        paused: !now.paused,
        growth: now.paused ? now.growth : "done",
      }));
    },
  };
}
