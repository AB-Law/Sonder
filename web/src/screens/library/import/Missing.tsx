/** What came in without something its file has, each with what. */
import type { ImportReport } from "../../../api/client";
import { notePath, openNote } from "../../../shared/noteAddress";

type Lost = NonNullable<ImportReport["missing"]>[number];

const WHAT: Record<Lost["kind"], (what: string) => string> = {
  link: (what) => `The link to “${what}” found no file. It stays as words.`,
  link_not_imported: (what) =>
    `The link to “${what}” leads to a file that did not come in. It stays as words.`,
  picture: (what) => `The picture “${what}” is not in the zip.`,
  picture_unusable: (what) =>
    `The picture “${what}” could not be kept. It must be PNG, JPEG, GIF or WebP, up to 10 MB.`,
  field: (what) => `“${what}” could not be set on this note.`,
};

function Row({ lost }: { lost: Lost }) {
  return (
    <li className="border-b border-line py-3 wrap-anywhere">
      <a
        href={notePath(lost.note_id)}
        className="font-semibold underline"
        onClick={(event) => {
          // A new tab or window is left to the browser.
          if (event.ctrlKey || event.metaKey || event.shiftKey) {
            return;
          }
          event.preventDefault();
          openNote(lost.note_id);
        }}
      >
        {lost.name === "" ? lost.path : (lost.name ?? lost.path)}
      </a>
      <p className="text-sm text-quiet">{WHAT[lost.kind](lost.what)}</p>
    </li>
  );
}

export function Missing({ report }: { report: ImportReport }) {
  const { missing = [], missing_total: total = 0 } = report;
  if (total === 0) {
    return null;
  }
  return (
    <section aria-labelledby="something-missing" className="grid gap-2">
      <h2 id="something-missing" className="font-writing text-2xl">
        Imported, but something is missing ({total})
      </h2>
      <ul className="border-t border-line">
        {missing.map((lost) => (
          <Row key={`${lost.path} ${lost.kind} ${lost.what}`} lost={lost} />
        ))}
      </ul>
      {total > missing.length && (
        <p className="text-sm text-quiet">
          The first {missing.length} are listed.
        </p>
      )}
    </section>
  );
}
