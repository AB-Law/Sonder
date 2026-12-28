/** What a row of note choices says, in the @ picker and on the map. */
import type { Choice } from "./linkChoices";

export function ChoiceLabel({ choice }: { choice: Choice }) {
  if (choice.kind === "retry") {
    return <span>Try again</span>;
  }
  const [name, kind] =
    choice.kind === "note"
      ? [choice.target.name, choice.target.kind]
      : [choice.name, "Create a new note"];
  return (
    <>
      <span className="truncate">{name}</span>
      <small>{kind}</small>
    </>
  );
}
