/** Reads something when a part of a screen opens: loading, failed or ready. */
import { useCallback, useEffect, useState } from "react";

export type Loaded<Value> =
  { kind: "loading" } | { kind: "failed" } | { kind: "ready"; value: Value };

/**
 * `load` answers null when it could not read, and must keep its identity between
 * renders. `replace` puts in a newer value without reading again.
 */
export function useLoad<Value>(load: () => Promise<Value | null>) {
  const [result, setResult] = useState<{
    load: typeof load;
    state: Loaded<Value>;
  }>({ load, state: { kind: "loading" } });
  const [attempt, setAttempt] = useState(0);

  const replace = useCallback(
    (value: Value) => {
      setResult({ load, state: { kind: "ready", value } });
    },
    [load],
  );

  useEffect(() => {
    let wanted = true;
    void load().then((value) => {
      if (!wanted) {
        return;
      }
      const state: Loaded<Value> =
        value === null ? { kind: "failed" } : { kind: "ready", value };
      setResult({ load, state });
    });
    return () => {
      wanted = false;
    };
  }, [load, attempt]);

  const retry = useCallback(() => {
    setResult({ load, state: { kind: "loading" } });
    setAttempt((count) => count + 1);
  }, [load]);

  // What was read for something else is never shown for this.
  const state: Loaded<Value> =
    result.load === load ? result.state : { kind: "loading" };
  return { state, retry, replace };
}
