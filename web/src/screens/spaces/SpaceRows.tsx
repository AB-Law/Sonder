import { editedWhen } from "../../shared/editedWhen";
import { spaceAddress } from "../../shared/spacesAddress";
import type { ListedSpace } from "./spacesApi";
import { TEMPLATE_NAMES } from "./templates";

function counted(notes: number): string {
  return notes === 1 ? "1 note" : `${String(notes)} notes`;
}

/** Such as "Story · Kept separate · 4 notes · edited today". */
function aboutLine({ space, notes, edited_at }: ListedSpace): string {
  return [
    TEMPLATE_NAMES[space.template],
    space.kept_separate && "Kept separate",
    counted(notes),
    edited_at && `edited ${editedWhen(edited_at)}`,
  ]
    .filter(Boolean)
    .join(" · ");
}

/** What its overview holds, and what was written in it last. */
function Inside({ contents, latest }: ListedSpace) {
  return (
    <div className="min-w-0 flex-[2_1_320px] wrap-anywhere">
      {contents.length > 0 && (
        <p className="text-sm">
          {contents
            .map((block) => `${block.type_name} ${String(block.count)}`)
            .join(" · ")}
        </p>
      )}
      {latest.length > 0 && (
        <p className="line-clamp-2 text-quiet">
          Latest: {latest.map((name) => name || "Untitled").join(", ")}
        </p>
      )}
    </div>
  );
}

/** One row per space, all of it a link. A row takes focus once made. */
export function SpaceRows({ spaces }: { spaces: ListedSpace[] }) {
  return (
    <ul>
      {spaces.map((listed) => (
        <li
          key={listed.space.id}
          id={`space-${listed.space.id}`}
          tabIndex={-1}
          className="relative flex flex-wrap items-center gap-x-8 gap-y-2 border-t border-line px-2.5 py-5 last:border-b hover:bg-panel"
        >
          <div className="min-w-0 flex-[1_1_260px]">
            <h2 className="font-writing text-[28px] break-words">
              <a
                href={spaceAddress(listed.space.id)}
                className="after:absolute after:inset-0"
              >
                {listed.space.name}
              </a>
            </h2>
            <p className="text-[13px] text-quiet">{aboutLine(listed)}</p>
          </div>
          <Inside {...listed} />
        </li>
      ))}
    </ul>
  );
}
