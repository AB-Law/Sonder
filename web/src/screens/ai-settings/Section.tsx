import type { ReactNode, Ref } from "react";

interface Props {
  id: string;
  title: string;
  children: ReactNode;
  headingRef?: Ref<HTMLHeadingElement>;
}

/** One short part of the screen, under its own heading. */
export function Section({ id, title, children, headingRef }: Props) {
  return (
    <section aria-labelledby={id} className="grid gap-2">
      <h2
        id={id}
        ref={headingRef}
        tabIndex={-1}
        className="font-writing text-2xl font-medium"
      >
        {title}
      </h2>
      {children}
    </section>
  );
}
