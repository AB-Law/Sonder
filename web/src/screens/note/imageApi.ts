/** The image calls, and the same limits the backend has, to refuse early. */
import { imagesAdd } from "../../api/client";

export const IMAGE_TYPES = [
  "image/png",
  "image/jpeg",
  "image/gif",
  "image/webp",
];
export const MAX_IMAGE_BYTES = 10 * 1024 * 1024;

const ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function isImageId(value: string): boolean {
  return ID.test(value);
}

/** Where the browser loads a picture from. The sign-in cookie goes with it. */
export function imageSource(imageId: string): string {
  return `/api/images/${encodeURIComponent(imageId)}`;
}

export function canKeep(file: File): boolean {
  return IMAGE_TYPES.includes(file.type) && file.size <= MAX_IMAGE_BYTES;
}

export type Upload = "added" | "not-a-picture" | "failed";

const REFUSALS = new Set([413, 415]);

export async function uploadImage(
  noteId: string,
  imageId: string,
  file: File,
): Promise<Upload> {
  const { response } = await imagesAdd({
    path: { note_id: noteId, image_id: imageId },
    body: file,
  });
  if (response?.ok) {
    return "added";
  }
  return REFUSALS.has(response?.status ?? 0) ? "not-a-picture" : "failed";
}
