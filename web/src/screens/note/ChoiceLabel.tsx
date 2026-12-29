/** What a row of note choices says, in the @ picker and on the map. */
import type { Target } from "./linkApi";
import type { Choice } from "./linkChoices";

function about({ kind, realLife }: Target): string {
  return realLife ? `Based on · real life ${kind.toLowerCase()}` : kind;
}

export function ChoiceLabel({ choice }: { choice: Choice }) {
  if (choice.kind === "retry") {
    return <span>Try again</span>;
  }
  const [name, kind] =
    choice.kind === "note"
      ? [choice.target.name, about(choice.target)]
      : [choice.name, "Create a new note"];
  return (
    <>
      <span className="truncate">{name}</span>
      <small>{kind}</small>
    </>
  );
}
