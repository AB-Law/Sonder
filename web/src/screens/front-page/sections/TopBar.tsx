import { PRIMARY } from "../../../shared/primaryStyle";
import type { AccountLink } from "../accountLinks";
import { TITLE, WRAP } from "../layout";

const SECTIONS = [
  ["#grow", "How it grows"],
  ["#features", "What it does"],
  ["#yours", "Your copy"],
] as const;

export function TopBar({ link }: { link: AccountLink }) {
  return (
    <header
      className={`${WRAP} flex items-center gap-7 pt-3.5 max-sm:justify-between`}
    >
      <span
        className={`${TITLE} flex min-h-11 items-center text-[30px] text-accent`}
      >
        Sonder
      </span>
      <nav
        aria-label="On this page"
        className="flex flex-1 gap-6 max-sm:hidden"
      >
        {SECTIONS.map(([href, name]) => (
          <a
            key={href}
            href={href}
            className="flex min-h-11 items-center text-[15px] font-medium text-quiet hover:text-ink"
          >
            {name}
          </a>
        ))}
      </nav>
      <a
        href={link.href}
        className={`${PRIMARY} flex min-h-11! items-center px-4.5! text-[15px]`}
      >
        {link.label}
      </a>
    </header>
  );
}
