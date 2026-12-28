import type { Content } from "../../shared/unsentStore";

/** The editor's document. It never changes, so it can be turned to JSON later. */
export interface Doc {
  textContent: string;
  toJSON: () => unknown;
}

export function contentOf(doc: Doc): Content {
  const json = doc.toJSON();
  return typeof json === "object" && json !== null ? { ...json } : {};
}
