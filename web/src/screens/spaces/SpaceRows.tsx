import { spaceAddress } from "../../shared/spacesAddress";
import type { ListedSpace } from "./spacesApi";
import { TEMPLATE_NAMES } from "./templates";

function counted(notes: number): string {
  return notes === 1 ? "1 note" : `${String(notes)} notes`;
}

/** One row per space, all of it a link. A row takes focus once made. */
export function SpaceRows({ spaces }: { spaces: ListedSpace[] }) {
  return (
    <ul>
      {spaces.map(({ space, notes }) => (
        <li
          key={space.id}
          id={`space-${space.id}`}
          tabIndex={-1}
          className="relative flex flex-wrap items-center justify-between gap-x-4 border-t border-line px-2.5 py-3 last:border-b"
        >
          <div className="min-w-0">
            <h2 className="font-writing text-xl break-words">
              <a
                href={spaceAddress(space.id)}
                className="after:absolute after:inset-0"
              >
                {space.name}
              </a>
            </h2>
            <p className="text-sm">
              {[
                TEMPLATE_NAMES[space.template],
                space.kept_separate && "Kept separate",
              ]
                .filter(Boolean)
                .join(" · ")}
            </p>
          </div>
          <p className="text-[13px] text-quiet">{counted(notes)}</p>
        </li>
      ))}
    </ul>
  );
}
