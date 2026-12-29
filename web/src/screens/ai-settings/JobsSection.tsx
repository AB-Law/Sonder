import { useRef, type MouseEvent } from "react";

import type { AiJob, LocalStatus, Spending } from "../../api/client";
import { BUTTON } from "../../shared/controlStyles";
import { notePath, openNote } from "../../shared/noteAddress";
import { retryJob } from "./aiSettingsApi";
import { failureWords } from "./aiWords";
import { Section } from "./Section";
import { NOTE, ROW, ROWS, TROUBLE } from "./styles";
import type { Change } from "./useAiSettings";

// A note has a job for each task. This one is named, so two rows don't look alike.
const PREPARING_SEARCH = "embed_note";
const FINDING_RELATED = "relate_notes";
const FINDING_CONNECTIONS = "find_connections";

// A first run over a whole library can queue thousands.
const SHOWN = 20;

export function waitingFor(local: LocalStatus, spending: Spending): string {
  if (local.state !== "running") {
    return "Waiting for AI on this computer";
  }
  return spending.paused ? "Waiting for the monthly limit" : "Waiting its turn";
}

function open(event: MouseEvent, noteId: string) {
  if (event.button === 0 && !event.ctrlKey && !event.metaKey) {
    event.preventDefault();
    openNote(noteId);
  }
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
    <Section id="jobs-name" title="Waiting and failed" headingRef={heading}>
      {jobs.length === 0 && <p className={NOTE}>Nothing is waiting.</p>}
      {jobs.length > 0 && (
        <ul className={ROWS}>
          {jobs.slice(0, SHOWN).map((job) => (
            <li key={`${job.note_id} ${job.task}`} className={ROW}>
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
                  {job.task === PREPARING_SEARCH && "Search by meaning: "}
                  {job.task === FINDING_RELATED && "Related notes: "}
                  {job.task === FINDING_CONNECTIONS && "Connections: "}
                  {job.status === "failed"
                    ? failureWords(job.attempts, job.failure)
                    : waiting}
                </p>
              </div>
              {job.status === "failed" && (
                <button
                  type="button"
                  className={BUTTON}
                  onClick={() => void retry(job)}
                >
                  Try again
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
      {hidden > 0 && <p className={NOTE}>And {hidden} more.</p>}
    </Section>
  );
}
