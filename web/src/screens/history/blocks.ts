/** The top-level blocks of a stored document: paragraphs, lists and so on. */
import type { StoredContent } from "../../shared/storedText";

export type Content = StoredContent;

export function blocksOf(content: Content): unknown[] {
  const blocks = content.content;
  return Array.isArray(blocks) ? blocks.map((block): unknown => block) : [];
}
