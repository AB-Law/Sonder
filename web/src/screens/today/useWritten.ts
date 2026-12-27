import { useEffect, useState } from "react";

import { savesDone } from "../../shared/pendingSaves";
import { writtenDays } from "./dayApi";

/**
 * Says which days have writing, from first to last. `refresh` changes when it
 * is worth asking again, and `changed` holds what was saved on this screen.
 */
export function useWritten(
  [first, last]: readonly [string, string],
  refresh: string,
  changed: ReadonlyMap<string, boolean>,
): (day: string) => boolean {
  const [days, setDays] = useState<ReadonlySet<string>>(new Set());

  useEffect(() => {
    let wanted = true;
    void savesDone()
      .then(() => writtenDays(first, last))
      .then((found) => {
        if (wanted) {
          setDays(new Set(found));
        }
      });
    return () => {
      wanted = false;
    };
  }, [first, last, refresh]);

  return (day) => changed.get(day) ?? days.has(day);
}
