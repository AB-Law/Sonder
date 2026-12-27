import { parts } from "./highlight";

/** A text with the words searched for marked. */
export function Marked({ text, query }: { text: string; query: string }) {
  return parts(text, query).map((part, index) =>
    part.found ? (
      <mark key={index} className="rounded-sm bg-highlight text-ink">
        {part.text}
      </mark>
    ) : (
      part.text
    ),
  );
}
