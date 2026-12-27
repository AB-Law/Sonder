import type { ReactNode } from "react";

import { PRIMARY } from "./primaryStyle";

interface Props {
  children: ReactNode;
  /** Work is under way. The button stays focusable, so focus is not lost. */
  busy?: boolean;
  onClick?: () => void;
}

/** The gold button. Without onClick it submits the form it is in. */
export function PrimaryButton({ children, busy = false, onClick }: Props) {
  return (
    <button
      type={onClick ? "button" : "submit"}
      aria-disabled={busy}
      onClick={onClick}
      className={`${PRIMARY} cursor-pointer aria-disabled:cursor-progress aria-disabled:opacity-70`}
    >
      {children}
    </button>
  );
}
