import type { ListedSpace } from "./spacesApi";
import { TEMPLATES } from "./templates";

function counted(notes: number): string {
  return notes === 1 ? "1 note" : `${String(notes)} notes`;
}

/** One row per space. A row takes focus, so it can be shown once made. */
export function SpaceRows({ spaces }: { spaces: ListedSpace[] }) {
  return (
    <ul>
      {spaces.map(({ space, notes }) => (
        <li
          key={space.id}
          id={`space-${space.id}`}
          tabIndex={-1}
          className="flex flex-wrap items-center justify-between gap-x-4 border-t border-line px-2.5 py-3 last:border-b"
        >
          <div className="min-w-0">
            <h2 className="font-writing text-xl break-words">{space.name}</h2>
            <p className="text-sm">
              {TEMPLATES[space.template].name}
              {space.kept_separate && " · Kept separate"}
            </p>
          </div>
          <p className="text-[13px] text-quiet">{counted(notes)}</p>
        </li>
      ))}
    </ul>
  );
}
