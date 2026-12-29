/** A space's two screens, shown while its timeline is switched on. */
import type { Space } from "../../api/client";
import { CHOSEN } from "../../shared/controlStyles";
import { spaceAddress, timelineAddress } from "../../shared/spacesAddress";

const TAB = `flex min-h-11 items-center rounded-lg px-3.5 text-sm font-medium ${CHOSEN}`;

interface Props {
  space: Space;
  on: "overview" | "timeline";
}

export function SpaceTabs({ space, on }: Props) {
  return (
    <nav aria-label={space.name} className="flex gap-1">
      <a
        href={spaceAddress(space.id)}
        className={TAB}
        aria-current={on === "overview" ? "page" : undefined}
      >
        Overview
      </a>
      <a
        href={timelineAddress(space.id)}
        className={TAB}
        aria-current={on === "timeline" ? "page" : undefined}
      >
        Timeline
      </a>
    </nav>
  );
}
