import type { ReactNode } from "react";

/** A problem with the whole screen, read out as soon as it appears. */
export function Notice({ children }: { children: ReactNode }) {
  return (
    <p role="alert" className="rounded-[10px] border border-danger px-3.5 py-3">
      {children}
    </p>
  );
}
