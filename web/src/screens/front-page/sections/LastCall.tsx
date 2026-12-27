import { PRIMARY } from "../../../shared/primaryStyle";
import type { AccountLink } from "../accountLinks";
import { SECTION_TITLE, WRAP } from "../layout";

export function LastCall({ link }: { link: AccountLink }) {
  return (
    <section
      className={`${WRAP} flex flex-wrap items-center justify-between gap-7 py-[clamp(80px,10vw,120px)]`}
    >
      <h2 className={SECTION_TITLE}>Start with one paragraph.</h2>
      <a href={link.href} className={`${PRIMARY} flex items-center`}>
        {link.label}
      </a>
    </section>
  );
}
