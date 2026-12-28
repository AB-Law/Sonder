/**
 * Drops what can sit in pasted text but is not a character: the null, and half
 * of a surrogate pair. The database refuses both, so the save would never work.
 */
import type { Version } from "../api/client";

// `\p{Cs}` with the u flag matches a surrogate only when it has no partner.
const NOT_TEXT = /\0|\p{Cs}/gu;

export function storableText(text: string): string {
  return text.replace(NOT_TEXT, "");
}

function storable(value: unknown): unknown {
  if (typeof value === "string") {
    return storableText(value);
  }
  if (Array.isArray(value)) {
    return value.map(storable).filter((item) => !isEmptyText(item));
  }
  return typeof value === "object" && value !== null
    ? storableFields(value)
    : value;
}

function storableFields(value: object): Record<string, unknown> {
  return Object.fromEntries(
    Object.entries(value).map(([key, field]) => [key, storable(field)]),
  );
}

/** The editor cannot open a text node with nothing in it. */
function isEmptyText(value: unknown): boolean {
  return (
    typeof value === "object" &&
    value !== null &&
    "text" in value &&
    value.text === ""
  );
}

export function storableContent(
  content: Version["content"],
): Version["content"] {
  return storableFields(content);
}
