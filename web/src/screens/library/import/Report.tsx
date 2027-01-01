/** What came of the last import, or that it stopped. */
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { BUTTON } from "../../../shared/controlStyles";
import { LIBRARY_ADDRESS } from "../../../shared/libraryAddress";
import { PRIMARY } from "../../../shared/primaryStyle";
import { Heading } from "./Heading";
import type { ImportReport } from "./importApi";
import { Missing } from "./Missing";
import { PdfResult } from "./PdfResult";
import { Problems } from "./Problems";

const NOTHING_NEW = "Nothing new to import";

/** How many files made something new, and how many were in already. */
function tally(report: ImportReport) {
  const { notes_added = 0, journal_pages_added = 0 } = report;
  return {
    added: notes_added + journal_pages_added,
    old: report.already_here ?? 0,
  };
}

function titleOf(report: ImportReport): string {
  const { added, old } = tally(report);
  if (report.not_imported?.length) {
    return added + old > 0 ? "Imported, with problems" : "Nothing was imported";
  }
  if (report.missing_total) {
    return "Imported, with problems";
  }
  return added === 0 && old > 0 ? NOTHING_NEW : "Imported";
}

function Counts({ report }: { report: ImportReport }) {
  const problems = report.not_imported?.length ?? 0;
  const counts: [string, number][] = [
    ["Notes added", report.notes_added ?? 0],
    ["Journal pages added", report.journal_pages_added ?? 0],
    ["Already here", report.already_here ?? 0],
  ];
  if (problems > 0) {
    counts.push(["Not imported", problems]);
  }
  return (
    <dl className="flex flex-wrap gap-2">
      {counts.map(([name, count]) => (
        <div
          key={name}
          className="flex-1 basis-35 rounded-[10px] bg-panel px-3.5 py-3"
        >
          <dt className="text-sm text-quiet">{name}</dt>
          <dd className="font-writing text-[28px]">{count}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Stopped({
  fileName,
  onTryAgain,
}: {
  fileName: string;
  onTryAgain: () => void;
}) {
  return (
    <div role="alert" className="grid justify-items-start gap-3">
      <Heading>The import stopped</Heading>
      <p className="wrap-anywhere text-quiet">{fileName}</p>
      <p>
        Sonder stopped answering. Notes already brought in are kept. Import the
        same file again to get the rest; nothing is copied twice.
      </p>
      <PrimaryButton onClick={onTryAgain}>Try again</PrimaryButton>
    </div>
  );
}

export function Report({
  report,
  onAnother,
}: {
  report: ImportReport;
  onAnother: () => void;
}) {
  const problems = report.not_imported ?? [];
  const cloud = report.cloud_allowed ? "allowed" : "not allowed";
  const { pdf } = report;
  const old = tally(report).old > 0;
  return (
    <div className="grid gap-5">
      <Heading>{titleOf(report)}</Heading>
      <p className="wrap-anywhere text-quiet">
        {report.file_name}
        {/* A file that was in already keeps the choice it came with. */}
        {!(pdf && old) && ` · cloud AI ${cloud}`}
      </p>
      {pdf ? <PdfResult made={pdf} old={old} /> : <Counts report={report} />}
      {titleOf(report) === NOTHING_NEW && (
        <p>
          Everything in this file is already in Sonder. No copies were made.
        </p>
      )}
      {problems.length > 0 && <Problems problems={problems} />}
      <Missing report={report} />
      <div className="flex flex-wrap items-center gap-2">
        <a href={LIBRARY_ADDRESS} className={`${PRIMARY} flex items-center`}>
          Open the Library
        </a>
        <button type="button" className={BUTTON} onClick={onAnother}>
          Import another file
        </button>
      </div>
    </div>
  );
}
