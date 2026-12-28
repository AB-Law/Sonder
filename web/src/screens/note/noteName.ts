import type { Paragraph } from "../../api/client";

/** A note's name is its first line with words, as the backend has it. */
export function nameOf(paragraphs: Paragraph[]): string {
  const first = paragraphs.find((paragraph) => paragraph.text.trim() !== "");
  return first?.text.trim().replace(/\s+/g, " ") ?? "";
}
