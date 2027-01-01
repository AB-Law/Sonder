/** The notes and journal pages edited last. */
import type { RecentWork } from "../../api/client";
import { notePath } from "../../shared/noteAddress";
import { RowLink } from "./RowLink";
import { recentLine, recentName, type Calendar } from "./words";

interface Props {
  recent: RecentWork[];
  calendar: Calendar;
}

export function RecentSection({ recent, calendar }: Props) {
  if (recent.length === 0) {
    return null;
  }
  return (
    <section aria-labelledby="recent-title">
      <h2 id="recent-title" className="mt-8 mb-1.5 text-sm font-semibold">
        Recent work
      </h2>
      <ul>
        {recent.map((work) => (
          <li
            key={work.note_id}
            className="flex flex-wrap items-center justify-between gap-x-4 border-t border-line px-2.5 py-2"
          >
            <div className="min-w-0 wrap-anywhere max-[720px]:basis-full">
              <RowLink
                to={
                  work.journal_day
                    ? `/today/${work.journal_day}`
                    : notePath(work.note_id)
                }
                name={recentName(work, calendar)}
              />
              {work.preview && (
                <p className="line-clamp-1 text-quiet">{work.preview}</p>
              )}
            </div>
            <p className="text-[13px] text-quiet">
              {recentLine(work, calendar)}
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}
