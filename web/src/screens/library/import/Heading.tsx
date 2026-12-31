import { useEffect, useRef, type ReactNode } from "react";

/**
 * The title of a step. When the button that led here is gone, it takes the
 * keyboard, so that the keyboard is not left at the top of the page.
 */
export function Heading({ children }: { children: ReactNode }) {
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (document.activeElement === document.body) {
      heading.current?.focus();
    }
  }, []);

  return (
    <h1
      ref={heading}
      tabIndex={-1}
      className="font-display text-[44px] leading-none"
    >
      {children}
    </h1>
  );
}
