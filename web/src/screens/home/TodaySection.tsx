/** Today's journal page: its date, its first line, and the way to it. */
import type { Today } from "../../api/client";
import { title } from "../../shared/dates";
import { PRIMARY } from "../../shared/primaryStyle";
import { followInApp } from "./RowLink";

export function TodaySection({ today }: { today: Today }) {
  return (
    <section
      aria-labelledby="today-title"
      className="flex flex-wrap items-center justify-between gap-3 border-b border-control px-2.5 pt-4 pb-5"
    >
      <div className="min-w-0 wrap-anywhere">
        <h2 id="today-title" className="font-writing text-[28px] font-medium">
          {title(today.day, today.day)}
        </h2>
        <p className="text-quiet">
          {today.written ? today.first_line : "Nothing written today yet."}
        </p>
      </div>
      <a
        href="/today"
        className={`${PRIMARY} inline-flex items-center justify-center max-[720px]:w-full`}
        onClick={(event) => {
          followInApp(event, "/today");
        }}
      >
        {today.written ? "Open today’s page" : "Start today’s page"}
      </a>
    </section>
  );
}
