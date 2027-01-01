/** The calls of the import tab: sending a file, and how the last one went. */
import {
  importLast,
  importStart,
  importStartPdf,
  type ImportReport,
} from "../../../api/client";

export type { ImportReport };

const MEGABYTE = 1024 * 1024;
/** As the server's limits, to say so before a long upload. */
export const MAX_ZIP_BYTES = 500 * MEGABYTE;
export const MAX_PDF_BYTES = 25 * MEGABYTE;

export const TOO_BIG =
  "A zip can be up to 500 MB, unpack to 2 GB and hold 20,000 files.";
export const PDF_TOO_BIG = "A PDF can be up to 25 MB and 2,000 pages.";
export const RUNNING_ALREADY =
  "An import is already running. Wait until it ends.";

const NO_ROOM = "There is no room left in your account for this.";
const REFUSALS = new Map([
  [409, RUNNING_ALREADY],
  [413, TOO_BIG],
  [415, "This is not a zip file that can be read."],
  [422, "There is no Markdown file in this zip."],
  [507, NO_ROOM],
]);
const PDF_REFUSALS = new Map([
  [409, RUNNING_ALREADY],
  [413, PDF_TOO_BIG],
  [507, NO_ROOM],
]);
/** The server read the PDF and could not use it. It says why. */
const UNREADABLE = new Set([415, 422]);
const NO_ANSWER = "Sonder did not answer. Try again.";

export function isPdf(name: string): boolean {
  return name.toLowerCase().endsWith(".pdf");
}

/** Null if it could not be read. The report is null before the first import. */
export async function readLast(): Promise<{
  report: ImportReport | null;
} | null> {
  const { data, response } = await importLast();
  return response?.ok ? { report: data ?? null } : null;
}

export type Started =
  | { report: ImportReport }
  | { refused: string }
  /** A PDF with nothing to import, and why. */
  | { unread: string };

async function sendZip(file: File, cloudAllowed: boolean): Promise<Started> {
  const { data, response } = await importStart({
    query: { file_name: file.name, cloud_allowed: cloudAllowed },
    body: file,
  });
  if (data) {
    return { report: data };
  }
  return { refused: REFUSALS.get(response?.status ?? 0) ?? NO_ANSWER };
}

function reasonIn(error: unknown): string | null {
  const detail =
    typeof error === "object" && error !== null && "detail" in error
      ? error.detail
      : null;
  return typeof detail === "string" ? detail : null;
}

async function sendPdf(file: File, cloudAllowed: boolean): Promise<Started> {
  const { data, error, response } = await importStartPdf({
    query: { file_name: file.name, cloud_allowed: cloudAllowed },
    body: file,
  });
  if (data) {
    return { report: data };
  }
  const status = response?.status ?? 0;
  const why = UNREADABLE.has(status) ? reasonIn(error) : null;
  return why
    ? { unread: why }
    : { refused: PDF_REFUSALS.get(status) ?? NO_ANSWER };
}

export interface Upload {
  name: string;
  reply: Promise<Started>;
}

// Kept outside the screen, so that coming back to it still shows the upload.
let current: Upload | null = null;

export function uploading(): Upload | null {
  return current;
}

export function upload(file: File, cloudAllowed: boolean): Upload {
  const send = isPdf(file.name) ? sendPdf : sendZip;
  const made = { name: file.name, reply: send(file, cloudAllowed) };
  current = made;
  void made.reply.finally(() => {
    current = null;
  });
  return made;
}
