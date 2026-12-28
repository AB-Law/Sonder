/** What a link can say, in the words shown for it. */
import type { LinkKind } from "../../../api/client";

export const KINDS: Record<LinkKind, string> = {
  relates_to: "relates to",
  causes: "causes",
  part_of: "part of",
  contradicts: "contradicts",
};

export function asKind(value: string): LinkKind | null {
  switch (value) {
    case "relates_to":
    case "causes":
    case "part_of":
    case "contradicts":
      return value;
    default:
      return null;
  }
}
