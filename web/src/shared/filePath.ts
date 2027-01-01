/** Where the browser opens a file kept with a note. */
export function filePath(fileId: string): string {
  return `/api/files/${fileId}`;
}
