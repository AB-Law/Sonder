import { useEffect, useRef } from "react";

interface Props {
  children: string;
  /** Takes the keyboard, as the button that led here is gone. */
  focus: boolean;
}

export function Heading({ children, focus }: Props) {
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (focus) {
      heading.current?.focus();
    }
  }, [focus]);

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
