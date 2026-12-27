import type { ReactNode } from "react";

interface Props {
  title: string;
  children: ReactNode;
}

export function Heading({ title, children }: Props) {
  return (
    <div>
      <h1 className="mb-2 font-display text-[44px] leading-none tracking-tight md:text-[50px]">
        {title}
      </h1>
      <p className="text-quiet">{children}</p>
    </div>
  );
}
