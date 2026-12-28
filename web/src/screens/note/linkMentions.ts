/** Which notes a stored document links to, and from which paragraph. */
import type { Content } from "./noteApi";
import { NOTE_LINK } from "./noteLink";

/** Each linked note, with the paragraphs that hold a link to it. */
export type Mentions = Map<string, string[]>;

interface Part {
  type?: unknown;
  attrs?: Record<string, unknown> | undefined;
  content?: unknown;
}

function isPart(value: unknown): value is Part {
  return typeof value === "object" && value !== null;
}

function textOf(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function add(found: Mentions, noteId: string, paragraph: string): void {
  found.set(noteId, [...(found.get(noteId) ?? []), paragraph]);
}

function walk(part: unknown, paragraph: string, found: Mentions): void {
  if (!isPart(part)) {
    return;
  }
  if (part.type === NOTE_LINK) {
    add(found, textOf(part.attrs?.noteId), paragraph);
    return;
  }
  // Lists and tables have no ID of their own: the paragraphs inside them do.
  const inside = textOf(part.attrs?.id) || paragraph;
  if (Array.isArray(part.content)) {
    for (const child of part.content) {
      walk(child, inside, found);
    }
  }
}

export function mentionsIn(content: Content): Mentions {
  const found: Mentions = new Map();
  walk(content, "", found);
  return found;
}
