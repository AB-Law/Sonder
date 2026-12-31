/** Your words, and the way to the paragraph they are cut from. */
import type { MouseEvent } from "react";

import type { AnswerPoint } from "../../api/client";
import { format } from "../../shared/dates";
import { goTo, notePath } from "../../shared/noteAddress";
import { change } from "./conversation";

const DATE = { day: "numeric", month: "long", year: "numeric" } as const;

/** A journal page is named by its day, and another note by its first line. */
function source(point: AnswerPoint): { name: string; date: string | null } {
  if (point.journal_day) {
    const day = format(point.journal_day, { ...DATE, weekday: "long" });
    return { name: `Journal, ${day}`, date: null };
  }
  const edited = new Date(point.edited_at).toLocaleDateString("en-GB", DATE);
  return { name: point.note_name || "Untitled", date: edited };
}

export function Quote({
  linkId,
  point,
}: {
  linkId: string;
  point: AnswerPoint;
}) {
  const path = notePath(point.note_id, point.paragraph_id);
  const { name, date } = source(point);

  function open(event: MouseEvent) {
    // A new tab or window is left to the browser.
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
      return;
    }
    event.preventDefault();
    change({ opened: { noteId: point.note_id, linkId } });
    goTo(path, null);
  }

  return (
    <figure className="assistant-quote">
      <blockquote>“{point.quote}”</blockquote>
      <figcaption>
        <a id={linkId} href={path} onClick={open}>
          {name}
        </a>
        {date && ` · ${date}`}
        {point.private && " · private"}
      </figcaption>
    </figure>
  );
}
