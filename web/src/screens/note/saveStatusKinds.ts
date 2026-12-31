/** Where a note's text is on its way to the server. */
export type SaveStatus =
  | "untouched"
  | "saving"
  | "saved"
  | "offline"
  | "full"
  | "signed-out"
  | "refused";

/** A save that ended this way did not reach the app. */
export const NOT_SENT = new Set<SaveStatus>([
  "offline",
  "full",
  "signed-out",
  "refused",
]);
