/** A space's screens. The timeline has a tab only while it is switched on. */
import type { Space } from "../../api/client";
import { CHOSEN } from "../../shared/controlStyles";
import {
  spaceAddress,
  spaceGraphAddress,
  timelineAddress,
} from "../../shared/spacesAddress";

const TAB = `flex min-h-11 items-center rounded-lg px-3.5 text-sm font-medium ${CHOSEN}`;

interface Props {
  space: Space;
  on: "overview" | "timeline" | "graph";
}

export function SpaceTabs({ space, on }: Props) {
  const tabs = [
    { name: "overview", words: "Overview", href: spaceAddress(space.id) },
    ...(space.switches.timeline
      ? [
          {
            name: "timeline",
            words: "Timeline",
            href: timelineAddress(space.id),
          },
        ]
      : []),
    { name: "graph", words: "Graph", href: spaceGraphAddress(space.id) },
  ];
  return (
    <nav aria-label={space.name} className="flex gap-1">
      {tabs.map((tab) => (
        <a
          key={tab.name}
          href={tab.href}
          className={TAB}
          aria-current={on === tab.name ? "page" : undefined}
        >
          {tab.words}
        </a>
      ))}
    </nav>
  );
}
