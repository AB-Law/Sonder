/** The note a PDF became, and a way to the file. */
import { filePath } from "../../../shared/filePath";
import type { ImportReport } from "./importApi";
import { NoteName } from "./NoteName";

type Made = NonNullable<ImportReport["pdf"]>;

function textOf({ pages, pages_with_text: read }: Made): string {
  if (read < pages) {
    return `The text of ${String(read)} of ${String(pages)} pages. The others have none to read.`;
  }
  return pages === 1
    ? "The text of 1 page"
    : `The text of ${String(pages)} pages`;
}

export function PdfResult({
  made,
  old,
}: Readonly<{ made: Made; old: boolean }>) {
  return (
    <section aria-labelledby="pdf-note" className="grid gap-2">
      <h2 id="pdf-note" className="font-writing text-2xl">
        {old ? "Already here" : "Added"}
      </h2>
      {made.name ? (
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 border-y border-line py-3">
          <div className="min-w-0 flex-1 basis-50 wrap-anywhere">
            <NoteName noteId={made.note_id} name={made.name} />
            <p className="text-sm text-quiet">{textOf(made)}</p>
          </div>
          <a
            href={filePath(made.file_id)}
            target="_blank"
            rel="noreferrer"
            className="text-accent underline"
          >
            Open the PDF
          </a>
        </div>
      ) : (
        <p>The note from this file has since been deleted.</p>
      )}
    </section>
  );
}
