/** The notes found: those with the words, then those close in meaning. */
import { useId, type ReactNode } from "react";

import type { FoundNote, MeaningState } from "../../api/client";
import { AiMark } from "../../shared/AiMark";
import { Result } from "./ResultRow";

interface GroupProps {
  mark?: ReactNode;
  name: string;
  matches: FoundNote[];
  query: string;
}

/** Nothing at all when the group is empty. */
function Group({ mark, name, matches, query }: GroupProps) {
  const heading = useId();
  if (matches.length === 0) {
    return null;
  }
  return (
    <section aria-labelledby={heading}>
      <h2 id={heading} className="mt-3 mb-1.5 text-sm font-semibold">
        {mark} {name}{" "}
        <small className="ml-1.5 font-normal text-quiet">
          {matches.length}
        </small>
      </h2>
      <ul aria-labelledby={heading}>
        {matches.map((match) => (
          <Result key={match.note_id} match={match} query={query} />
        ))}
      </ul>
    </section>
  );
}

function Nothing({ meaning }: { meaning: MeaningState }) {
  return (
    <div className="border-t border-line py-10">
      <h2 className="font-writing text-2xl font-medium">Nothing matches</h2>
      <p>
        {meaning === "used"
          ? "No note has these words, and none is close in meaning. Try saying it another way, or clear the filters."
          : "No note has these exact words. Try fewer of them, or clear the filters."}
      </p>
    </div>
  );
}

interface Props {
  matches: FoundNote[];
  meaning: MeaningState;
  query: string;
}

export function Results({ matches, meaning, query }: Props) {
  if (matches.length === 0) {
    return <Nothing meaning={meaning} />;
  }
  const words = matches.filter((match) => match.matched_by === "words");
  const close = matches.filter((match) => match.matched_by === "meaning");
  return (
    <>
      {words.length === 0 && (
        <p className="text-quiet">No note has the words “{query}”.</p>
      )}
      <Group name="Has your words" matches={words} query={query} />
      <Group
        mark={<AiMark />}
        name="Close in meaning"
        matches={close}
        query={query}
      />
    </>
  );
}
