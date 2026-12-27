import { useEffect, type ReactNode } from "react";

import { FRONT_PAGE_ADDRESS } from "../../session/address";

import { Threads } from "./Threads";

/** Register and sign in: the name and picture beside the form. */
export function AccountLayout({ children }: { children: ReactNode }) {
  // The front page may have been scrolled far down when a form was chosen.
  useEffect(() => {
    document.documentElement.scrollTop = 0;
  }, []);

  return (
    <div className="grid min-h-dvh content-start md:grid-cols-2 md:content-stretch">
      <aside className="flex flex-col justify-between gap-8 border-b border-line bg-panel px-5 py-3 md:border-r md:border-b-0 md:px-[clamp(20px,4vw,48px)] md:pt-5 md:pb-12">
        <a
          href={FRONT_PAGE_ADDRESS}
          className="flex min-h-11 items-center self-start font-display text-3xl text-accent"
        >
          Sonder
        </a>
        <p className="hidden font-display text-[clamp(46px,5.6vw,80px)] leading-none tracking-tight md:block">
          No thought
          <br />
          <em className="text-accent">stands alone.</em>
        </p>
        <div className="hidden md:block">
          <Threads />
        </div>
      </aside>
      <main className="arrive grid grid-cols-[minmax(0,380px)] place-content-center gap-5 px-5 py-9 md:px-6 md:py-12">
        {children}
      </main>
    </div>
  );
}
