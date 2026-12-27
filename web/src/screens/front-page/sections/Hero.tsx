import { PRIMARY } from "../../../shared/primaryStyle";
import type { AccountLink } from "../accountLinks";
import { TITLE, WRAP } from "../layout";

export function Hero({ link }: { link: AccountLink }) {
  return (
    <section className={`${WRAP} arrive pt-[clamp(40px,6vw,72px)]`}>
      <h1
        className={`${TITLE} text-[clamp(60px,11.5vw,150px)] leading-[0.95]!`}
      >
        No thought
        <br />
        <em className="text-accent">stands alone.</em>
      </h1>
      <div className="mt-8 flex flex-wrap items-end justify-between gap-x-12 gap-y-6">
        <p className="max-w-[540px] text-[19px]">
          Write your journal, ideas and stories in one place. Sonder finds what
          connects them, so you never have to file a thing.
        </p>
        <a
          href={link.href}
          className={`${PRIMARY} flex items-center justify-center max-sm:w-full`}
        >
          {link.label}
        </a>
      </div>
    </section>
  );
}
