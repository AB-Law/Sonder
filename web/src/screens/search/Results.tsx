import type { MouseEvent } from "react";

import type { FoundNote } from "../../api/client";
import { notePath, openNote } from "../../shared/noteAddress";
import { Marked } from "./Marked";

function shortDay(when: string): string {
  const day = new Date(when);
  const thisYear = day.getFullYear() === new Date().getFullYear();
  return day.toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: thisYear ? undefined : "numeric",
  });
}

/** A plain click stays in the app. Others, such as for a new tab, are left. */
function open(event: MouseEvent, match: FoundNote): void {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
    return;
  }
  event.preventDefault();
  openNote(match.note_id, match.paragraph_id);
}

/** Such as "My story · Book · 24 December". Spaces and type only if it has any. */
function aboutLine({ spaces, type_name, edited_at }: FoundNote): string {
  return [...spaces, type_name, shortDay(edited_at)]
    .filter(Boolean)
    .join(" · ");
}

function Result({ match, query }: { match: FoundNote; query: string }) {
  return (
    <li className="flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-line px-2.5 py-3.5 focus-within:bg-panel">
      <div className="min-w-0 flex-[1_1_300px] wrap-anywhere">
        <a
          href={notePath(match.note_id, match.paragraph_id)}
          onClick={(event) => {
            open(event, match);
          }}
          className="block min-h-7 font-writing text-xl font-medium hover:text-accent"
        >
          <Marked text={match.name || "Untitled"} query={query} />
        </a>
        <p>
          <Marked text={match.snippet} query={query} />
        </p>
      </div>
      <p className="text-[13px] text-quiet">{aboutLine(match)}</p>
    </li>
  );
}

export function Results({
  matches,
  query,
}: {
  matches: FoundNote[];
  query: string;
}) {
  if (matches.length === 0) {
    return (
      <div className="border-t border-line py-10">
        <h2 className="font-writing text-2xl font-medium">Nothing matches</h2>
        <p>
          Search finds the exact words. Try fewer of them, or clear the filters.
        </p>
      </div>
    );
  }
  return (
    <ul aria-label="Results">
      {matches.map((match) => (
        <Result key={match.note_id} match={match} query={query} />
      ))}
    </ul>
  );
}
