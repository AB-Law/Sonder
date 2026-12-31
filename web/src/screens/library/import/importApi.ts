/** The calls of the import tab: sending a zip, and how the last one went. */
import {
  importLast,
  importStart,
  type ImportReport,
} from "../../../api/client";

export type { ImportReport };

/** As the server's limit, to say so before a long upload. */
export const MAX_ZIP_BYTES = 500 * 1024 * 1024;

export const TOO_BIG =
  "A zip can be up to 500 MB, unpack to 2 GB and hold 20,000 files.";
export const RUNNING_ALREADY =
  "An import is already running. Wait until it ends.";

const REFUSALS = new Map([
  [409, RUNNING_ALREADY],
  [413, TOO_BIG],
  [415, "This is not a zip file that can be read."],
  [422, "There is no Markdown file in this zip."],
  [507, "There is no room left in your account for this."],
]);
const NO_ANSWER = "Sonder did not answer. Try again.";

/** Null if it could not be read. The report is null before the first import. */
export async function readLast(): Promise<{
  report: ImportReport | null;
} | null> {
  const { data, response } = await importLast();
  return response?.ok ? { report: data ?? null } : null;
}

export type Started = { report: ImportReport } | { refused: string };

async function send(file: File, cloudAllowed: boolean): Promise<Started> {
  const { data, response } = await importStart({
    query: { file_name: file.name, cloud_allowed: cloudAllowed },
    body: file,
  });
  if (data) {
    return { report: data };
  }
  return { refused: REFUSALS.get(response?.status ?? 0) ?? NO_ANSWER };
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
  const made = { name: file.name, reply: send(file, cloudAllowed) };
  current = made;
  void made.reply.finally(() => {
    current = null;
  });
  return made;
}
