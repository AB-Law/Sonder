/** The files that did not come in, each with why. */
import type { MouseEvent } from "react";

import type { Problem } from "../../../api/client";
import { notePath, openNote } from "../../../shared/noteAddress";
import { openDay } from "../../../shared/todayAddress";

const WHY: Record<Problem["reason"], string> = {
  damaged: "The file is damaged and could not be read.",
  too_big: "The file is larger than 2 MB.",
  changed: "Changed since you last imported it. Your note was left as it is.",
  day_has_page: "That day already has a journal page. Yours was left as it is.",
};

/** Opens in place, unless the click asks for a new tab or window. */
function inPlace(event: MouseEvent, open: () => void) {
  if (event.ctrlKey || event.metaKey || event.shiftKey) {
    return;
  }
  event.preventDefault();
  open();
}

/** What of yours was left as it is, if the report names it. */
function yours({ note_id, day }: Problem) {
  if (day) {
    return {
      words: "Open that day",
      href: `/today/${day}`,
      open: () => {
        openDay(day);
      },
    };
  }
  if (note_id) {
    return {
      words: "Open your note",
      href: notePath(note_id),
      open: () => {
        openNote(note_id);
      },
    };
  }
  return null;
}

function Row({ problem }: { problem: Problem }) {
  const link = yours(problem);
  return (
    <li className="flex flex-wrap items-center justify-between gap-x-4 border-b border-line py-3">
      <div className="min-w-0 wrap-anywhere">
        <p className="font-semibold">{problem.path}</p>
        <p className="text-sm text-quiet">{WHY[problem.reason]}</p>
      </div>
      {link && (
        <a
          href={link.href}
          className="flex min-h-11 items-center text-accent underline"
          onClick={(event) => {
            inPlace(event, link.open);
          }}
        >
          {link.words}
        </a>
      )}
    </li>
  );
}

export function Problems({ problems }: { problems: Problem[] }) {
  return (
    <section aria-labelledby="not-imported" className="grid gap-2">
      <h2 id="not-imported" className="font-writing text-2xl">
        Not imported ({problems.length})
      </h2>
      <ul className="border-t border-line">
        {problems.map((problem) => (
          <Row key={problem.path} problem={problem} />
        ))}
      </ul>
    </section>
  );
}
