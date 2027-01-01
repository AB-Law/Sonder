import { useRef, type MouseEvent } from "react";

import type { AiJob } from "../../api/client";
import { BUTTON } from "../../shared/controlStyles";
import { notePath, openNote } from "../../shared/noteAddress";
import { retryJob, type Everything } from "./aiSettingsApi";
import { failureWords } from "./aiWords";
import { NOTE, ROW, ROWS, TROUBLE } from "./styles";
import type { Change } from "./useAiSettings";

// A note has a job for each task. These are named, so two rows don't look alike.
const LABELS = new Map([
  ["embed_note", "Search by meaning: "],
  ["relate_notes", "Related notes: "],
  ["find_connections", "Connections: "],
  ["find_views", "Your views: "],
  ["find_contradictions", "Contradictions: "],
]);

// A first run over a whole library can queue thousands.
const SHOWN = 20;

export function waitingFor({ settings, local, spending }: Everything): string {
  const noModel = local.state !== "running";
  if (settings.runs_on === "computer") {
    return noModel ? "Waiting for AI on this computer" : "Waiting its turn";
  }
  if (spending.paused) {
    return "Waiting for the monthly limit";
  }
  // A job does not say whether its note is private.
  return noModel && settings.can_choose_where !== false
    ? "Waiting its turn, or for AI on this computer"
    : "Waiting its turn";
}

function open(event: MouseEvent, noteId: string) {
  if (event.button === 0 && !event.ctrlKey && !event.metaKey) {
    event.preventDefault();
    openNote(noteId);
  }
}

interface RowProps {
  job: AiJob;
  waiting: string;
  onRetry: () => void;
}

function JobRow({ job, waiting, onRetry }: RowProps) {
  return (
    <li className={ROW}>
      <div className="min-w-0 flex-1 basis-60 wrap-anywhere">
        <a
          href={notePath(job.note_id)}
          className="font-writing text-[19px] underline-offset-4 hover:underline"
          onClick={(event) => {
            open(event, job.note_id);
          }}
        >
          {job.note_name || "Untitled note"}
        </a>
        <p className={job.status === "failed" ? TROUBLE : NOTE}>
          {LABELS.get(job.task)}
          {job.status === "failed"
            ? failureWords(job.attempts, job.failure)
            : waiting}
        </p>
      </div>
      {job.status === "failed" && (
        <button type="button" className={BUTTON} onClick={onRetry}>
          Try again
        </button>
      )}
    </li>
  );
}

function counted(jobs: number): string {
  return jobs === 0 ? "Nothing is waiting." : `${String(jobs)} to do`;
}

interface Props {
  jobs: AiJob[];
  waiting: string;
  change: Change;
}

export function JobsSection({ jobs, waiting, change }: Props) {
  const heading = useRef<HTMLHeadingElement>(null);
  const hidden = jobs.length - SHOWN;

  async function retry(job: AiJob) {
    if (await change(retryJob(job), "Trying again.")) {
      // The button pressed is gone.
      heading.current?.focus();
    }
  }

  return (
    <section aria-labelledby="jobs-name" className="border-b border-line">
      {/* Closed unless something needs you. */}
      <details open={jobs.some((job) => job.status === "failed") || undefined}>
        <summary className="cursor-pointer py-3">
          <h2
            id="jobs-name"
            ref={heading}
            tabIndex={-1}
            className="inline font-semibold"
          >
            Waiting and failed
          </h2>
          <span className={`ml-2 ${NOTE}`}>{counted(jobs.length)}</span>
        </summary>
        <div className="grid gap-2 pb-3">
          {jobs.length > 0 && (
            <ul className={ROWS}>
              {jobs.slice(0, SHOWN).map((job) => (
                <JobRow
                  key={`${job.note_id} ${job.task}`}
                  job={job}
                  waiting={waiting}
                  onRetry={() => void retry(job)}
                />
              ))}
            </ul>
          )}
          {hidden > 0 && <p className={NOTE}>And {hidden} more.</p>}
        </div>
      </details>
    </section>
  );
}
