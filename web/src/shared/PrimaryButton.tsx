import type { ReactNode } from "react";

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
      className="min-h-12 cursor-pointer rounded-[10px] bg-accent px-6 font-semibold text-on-accent transition-colors hover:bg-accent-hover aria-disabled:cursor-progress aria-disabled:opacity-70"
    >
      {children}
    </button>
  );
}
