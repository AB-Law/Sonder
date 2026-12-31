/** An answer: the AI's points, each shown by your own words. */
import type { Reply } from "../../api/client";
import { AiMark } from "../../shared/AiMark";
import { Quote } from "./Quote";

const PLAIN = {
  found_nothing: {
    title: "Found nothing",
    text: "Nothing you wrote there answers this. Try other words, or ask about another world.",
  },
  cannot_answer_fully: {
    title: "This version can’t answer that fully",
    text: "It reads only the paragraphs closest to a question, not every note, so it will not guess at themes or compare everyone. Ask about one topic or one person instead.",
  },
};

function leftOut(count: number): string {
  const what =
    count === 1
      ? "1 private paragraph was"
      : `${String(count)} private paragraphs were`;
  return `${what} left out. Ask with “This computer” to include them.`;
}

export function Answer({ turnId, reply }: { turnId: number; reply: Reply }) {
  const points = reply.points ?? [];
  const left = reply.left_out ?? 0;

  return (
    <>
      {left > 0 && (
        <p className="assistant-notice" role="note">
          {leftOut(left)}
        </p>
      )}
      {reply.words_only && (
        <p className="assistant-notice" role="note">
          Search by meaning is off, so paragraphs were found by their words
          only.
        </p>
      )}
      {reply.outcome === "answered" ? (
        <>
          <p className="sr-only" role="status">
            Answer ready.
          </p>
          <ol className="assistant-points">
            {points.map((point, index) => (
              <li key={`${point.paragraph_id}-${String(index)}`}>
                <p>
                  <AiMark /> {point.says}
                </p>
                <Quote
                  linkId={`quote-${String(turnId)}-${String(index)}`}
                  point={point}
                />
              </li>
            ))}
          </ol>
        </>
      ) : (
        <div role="status">
          <h3>{PLAIN[reply.outcome].title}</h3>
          <p>{PLAIN[reply.outcome].text}</p>
        </div>
      )}
    </>
  );
}
