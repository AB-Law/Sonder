import { TITLE, WRAP } from "../layout";

export function Footer() {
  return (
    <footer className="border-t border-line text-sm text-quiet">
      <div
        className={`${WRAP} flex flex-wrap items-center justify-between gap-x-6 gap-y-1 pt-4 pb-6`}
      >
        <span className={`${TITLE} text-[30px] text-accent`}>Sonder</span>
        <span>For personal use, on your own computer.</span>
      </div>
    </footer>
  );
}
