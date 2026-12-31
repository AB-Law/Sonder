/** The name of a row, which opens its note. */
import type { MouseEvent } from "react";

import { goTo } from "../../shared/noteAddress";

/** A plain click stays in the app. Others, such as for a new tab, are left. */
export function followInApp(event: MouseEvent, address: string): void {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
    return;
  }
  event.preventDefault();
  goTo(address, null);
}

export function RowLink({ to, name }: { to: string; name: string }) {
  return (
    <a
      href={to}
      className="flex min-h-11 items-center font-writing text-xl hover:text-accent"
      onClick={(event) => {
        followInApp(event, to);
      }}
    >
      {name}
    </a>
  );
}
